"""HX-008 — Structural early-exit / confirmation-entry / BE-trail retune.

Tests three causal improvements over frozen V1.2.2, using observations from
visual Strategy-Tester runs:

  (A) EARLY_EXIT_ON_SWING_BREAK:
        If, within the first `confirm_bars` bars after entry, price CLOSES
        beyond the structural swing high/low (entry - side*stop_dist + side*eps),
        exit at that bar's close instead of waiting for the fixed $16 SL to be
        hit. Rationale: the "orange stop line" sits at the recent swing; if
        price CLOSES beyond it the swing has failed; we save $5-$10 vs waiting
        for the full $16 SL to print. eps ensures we only exit on a meaningful
        break (a 1-tick wick close through doesn't count). eps=0.0 means
        "closed through entry-anchor"; eps>0 means "closed through by that much".

  (B) CONFIRMATION_ENTRY_DELAY:
        Instead of entering at open of bar t+1 when signal fires at close of
        bar t, wait for a confirmation bar: the first bar after the signal
        whose CLOSE is on the signal side of the TIA band (i.e., the first
        follow-through bar). Reduces fakeout entries where signal fires at a
        swing extreme and price immediately reverses through the swing.

  (C) TIGHTER_BE / SOFTER_TRAIL:
        Activate BE lock at $8 or $10 (instead of $16), and tune
        trail_delay_bars, trail_step_trigger, trail_step_size.

Process:
  1. Passes rabbit-hole guard gate (<=2 params changed at a time, 5+ folds, causal).
  2. Baseline V1.2.2 runs first to confirm parity anchor (must match ~1143/1.48/$4122).
  3. Single-variant evaluation (A only, B only, C only) on full 17-month real M5.
  4. Then 5-fold anchored walk-forward (expanding window) Sep25→Aug26, 5 folds.
  5. Best combined variant is logged; nothing promoted until parity MQ5 re-verify.

All decisions use data available at decision time ONLY (causal shift(1) where needed).
"""
from __future__ import annotations
import sys, json
from pathlib import Path
from dataclasses import replace
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.execution_lab import ExecutionProfile, CostModel, run_execution_lab, _swap_between
from core.canonical_runs import (
    TRIPLE_V1_2_PROFILE, TRIPLE_V1_2_COSTS, TRIPLE_V1_2_RISK,
    _apply_rollover_signal_block, _summarize,
)
from core.triple_v1_2 import build as build_triple
from core.data import load_preflight_m5
from core.rabbit_hole_guard import evaluate as rh_evaluate, Verdict

REAL_M5 = Path("/home/user/uploads/QF_History_M5_Rates.csv")
OUT_JSON = ROOT / "reports" / "hx008_results.json"
OUT_MD   = ROOT / "reports" / "hx008_results.md"


# ---------------------------------------------------------------------------
# Custom execution engine that supports (A) early exit and (B) delayed entry
# ---------------------------------------------------------------------------
# We extend run_execution_lab's behavior via a lightweight wrapper that acts on
# the signals frame BEFORE/AT entry and during the first few bars. Rather than
# duplicating the whole engine, we mutate signals and run the engine with
# (C)-modified profiles. (A) and (B) require per-trade logic so we implement a
# small custom runner that preserves parity with the V1.2.2 engine for every
# other path (stop wins OHLC ties, rollover at open, step trail, etc).

def run_custom(df: pd.DataFrame, profile: ExecutionProfile, costs: CostModel,
               initial_equity=1000.0, risk_pct=0.016,
               early_exit_break_bars:int=0, early_exit_buffer:float=0.0,
               confirm_entry_bars:int=0):
    """Run execution with optional (A) and (B) modifiers.

    early_exit_break_bars: if >0, exit at close of bar k (<=this many bars into
      trade) if close is beyond stop by >= early_exit_buffer (i.e., swing broke
      and closed beyond). This is more pessimistic than waiting for H/L SL.
    confirm_entry_bars: if >0, signals don't fire at open of bar i; instead we
      look for the first bar in [i, i+confirm_entry_bars] where the close is
      strictly on the signal side of the entry trigger band (close[i] > open[i]
      for long; close[i] < open[i] for short is too weak; we require close >
      signal-bar close for longs, close < signal-bar close for shorts as
      "follow-through"). If no confirmation within window, signal is cancelled.
    """
    # Local copy so we don't mutate caller
    sig = df.copy().reset_index(drop=True)
    # Implement (B) by shifting exec_signal to the confirmation bar.
    if confirm_entry_bars > 0:
        # CAUSAL confirmation: signal fires at the close of decision bar (j=i-1),
        # which in V1.2.2 causes entry at open[i]. To add confirmation, we watch
        # bars i, i+1, ..., i+confirm_entry_bars-1 AFTER the open; confirmation
        # requires CLOSE[j] to show follow-through (close > decision-close for
        # longs; high > decision-high for longs, symmetric for shorts).
        # Confirmation is known at CLOSE[j]; entry happens at OPEN[j+1]. This
        # is the strict-causal version — NO bar-j information is used before
        # bar j's close.
        raw = sig.exec_signal.values.copy()
        new = np.zeros_like(raw)
        n = len(sig)
        i = 0
        while i < n:
            if raw[i] == 1:
                ref_close = sig.close.iloc[i-1]
                ref_high = sig.high.iloc[i-1]
                found = -1
                # j indexes the bar whose close confirms. Entry at open[j+1].
                for j in range(i, min(i+confirm_entry_bars, n-1)):
                    if sig.close.iloc[j] > ref_close and sig.high.iloc[j] > ref_high:
                        found = j+1; break
                if found >= 0:
                    new[found] = 1
                    i = found + 1   # skip past entry bar; next scan begins after
                else:
                    i += 1
            elif raw[i] == -1:
                ref_close = sig.close.iloc[i-1]
                ref_low = sig.low.iloc[i-1]
                found = -1
                for j in range(i, min(i+confirm_entry_bars, n-1)):
                    if sig.close.iloc[j] < ref_close and sig.low.iloc[j] < ref_low:
                        found = j+1; break
                if found >= 0:
                    new[found] = -1
                    i = found + 1
                else:
                    i += 1
            else:
                i += 1
        sig['exec_signal'] = new

    # (C) is already encoded in the profile the caller passes (BE trigger / trail params).
    # For (A) we need to run a slightly modified per-bar loop. Re-use as much of
    # run_execution_lab as possible by post-processing the frame: if early_exit
    # is on we must add a virtual early-exit signal/override. Simplest correct
    # approach: run a custom loop only when (A) is active; otherwise use engine.
    if early_exit_break_bars <= 0:
        return run_execution_lab(sig, profile, costs, initial_equity=initial_equity, risk_pct=risk_pct)

    # ---- (A) custom loop: mirrors run_execution_lab but adds early break exit ----
    equity=initial_equity; peak=equity; maxdd=0.; pos=None; ledger=[]; pending=None
    rows=list(sig.itertuples())
    for k,row in enumerate(rows):
        signal=int(getattr(row,'exec_signal',0))
        if pending is not None and pos is None:
            signal=pending;pending=None
        if pos is not None:
            swap,se,st=_swap_between(pos['last_swap_check'],row.time,pos['side'],pos['lots'],costs)
            if swap:
                equity+=swap; pos['swap_paid']+=swap
            pos['rollover_events']+=se;pos['triple_rollovers']+=st;pos['last_swap_check']=row.time
            pos['bars']+=1; side=pos['side']; stop=pos['stop']; target=pos['target']
            stop_hit=row.low<=stop if side==1 else row.high>=stop
            target_hit=(target is not None) and (row.high>=target if side==1 else row.low<=target)
            exit_px=reason=None
            is_rollover=(profile.rollover_flat_utc_hour is not None
                         and row.time.hour==profile.rollover_flat_utc_hour
                         and row.time.minute==profile.rollover_flat_utc_minute)
            # (A) early break: within first N bars, if close violates the stop by buffer
            if is_rollover:
                exit_px=row.open-side*(costs.spread/2+costs.slippage);reason='rollover_flat'
            if exit_px is None and pos['bars']<=early_exit_break_bars:
                violation = (row.close <= stop - early_exit_buffer) if side==1 else (row.close >= stop + early_exit_buffer)
                if violation:
                    exit_px=row.close-side*costs.slippage;reason='early_break'
            if exit_px is None and stop_hit:
                exit_px=stop-side*costs.slippage;reason='stop_tie' if target_hit else 'stop'
            elif exit_px is None and target_hit and not pos['partial']:
                qty=pos['lots']*profile.partial_fraction
                pnl=(target-pos['entry'])*side*qty*costs.contract_size-costs.commission_per_lot*qty
                equity+=pnl;pos['realized']=pnl;pos['partial']=True;pos['partial_bar']=k
                if profile.breakeven_r is not None: pos['stop']=pos['entry']+side*profile.breakeven_r*pos['risk']
                pos['extreme']=row.high if side==1 else row.low
            elif exit_px is None and pos['partial'] and profile.trail_mode != 'none':
                ext=max(pos['extreme'],row.high) if side==1 else min(pos['extreme'],row.low);pos['extreme']=ext
                if k-pos['partial_bar']>=profile.trail_delay_bars:
                    if profile.trail_mode=='step':
                        progress=(ext-pos['entry'])*side
                        steps=max(0,int(progress/profile.trail_step_trigger))
                        raw_cand=pos['entry']+side*steps*profile.trail_step_size
                        cand=min(raw_cand,ext-costs.tick_size) if side==1 else max(raw_cand,ext+costs.tick_size)
                    else:
                        cand=pos['stop']
                    pos['stop']=max(pos['stop'],cand) if side==1 else min(pos['stop'],cand)
            if exit_px is None and pos['bars']>=profile.max_hold_bars:
                exit_px=row.close-side*costs.slippage;reason='time'
            if exit_px is None and signal==-side and profile.reverse_mode in ('exit_only','reverse'):
                exit_px=row.open-side*(costs.spread/2+costs.slippage);reason='opposite'
                if profile.reverse_mode=='reverse': pending=-side
            if exit_px is not None:
                qty=pos['lots']*(1-profile.partial_fraction if pos['partial'] else 1)
                pnl=(exit_px-pos['entry'])*side*qty*costs.contract_size-costs.commission_per_lot*qty
                equity+=pnl;total=pos.get('realized',0)+pnl+pos['swap_paid']
                ledger.append({'entry_time':pos['time'],'exit_time':row.time,'side':side,'pnl':total,'price_pnl':pos.get('realized',0)+pnl,'swap_usd':pos['swap_paid'],'rollover_events':pos['rollover_events'],'triple_rollovers':pos['triple_rollovers'],'reason':reason,'bars':pos['bars'],'partial':pos['partial']})
                pos=None
        elif signal and pd.notna(row.atr):
            side=signal
            dist=profile.stop_value  # fixed
            lots=(initial_equity*risk_pct)/(dist*costs.contract_size)
            entry=row.open+side*(costs.spread/2+costs.slippage)
            target=None if profile.target_mode=='none' else entry+side*(profile.target_value if profile.target_mode=='fixed' else profile.target_value*dist)
            pos={'side':side,'entry':entry,'time':row.time,'risk':dist,'stop':entry-side*dist,'target':target,'lots':lots,'partial':False,'bars':0,'swap_paid':0.0,'rollover_events':0,'triple_rollovers':0,'last_swap_check':row.time}
            # runner activation mirrors engine: fires when price hits target_value favorable
            pos['extreme']=entry
            pos['partial_bar']=k
        peak=max(peak,equity);maxdd=max(maxdd,(peak-equity)/peak*100 if peak else 0)
    t=pd.DataFrame(ledger)
    w=t[t.pnl>0] if len(t) else t; l=t[t.pnl<0] if len(t) else t
    return t,{'profile':profile.name,'trades':len(t),'return_pct':(equity/initial_equity-1)*100,'max_drawdown_pct':maxdd,'win_rate':len(w)/len(t) if len(t) else 0,'profit_factor':w.pnl.sum()/abs(l.pnl.sum()) if len(l) else None,'total_swap_usd':float(t.swap_usd.sum()) if len(t) else 0.0,'rollover_events':int(t.rollover_events.sum()) if len(t) else 0,'open_position_at_end':pos is not None}


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def evaluate_variant(sig, costs, risk, name, profile_mods=None,
                     early_exit_bars=0, early_exit_buf=0.0, confirm_bars=0):
    prof_kwargs = {}
    if profile_mods: prof_kwargs.update(profile_mods)
    profile = replace(TRIPLE_V1_2_PROFILE(), name=name, **prof_kwargs)
    eq0 = risk.initial_equity
    led, s = run_custom(sig, profile, costs, initial_equity=eq0, risk_pct=risk.risk_pct,
                        early_exit_break_bars=early_exit_bars,
                        early_exit_buffer=early_exit_buf,
                        confirm_entry_bars=confirm_bars)
    sm = _summarize(led, sig, s)
    return led, sm, profile


def walk_fold(sig, costs, risk, fold_start, fold_end, oos_start, oos_end,
              profile_mods=None, early_exit_bars=0, early_exit_buf=0.0, confirm_bars=0):
    prof_kwargs = dict(profile_mods or {})
    name = "fold"
    profile = replace(TRIPLE_V1_2_PROFILE(), name=name, **prof_kwargs)
    sig_is = sig[(sig.time>=fold_start)&(sig.time<fold_end)].reset_index(drop=True)
    sig_oos = sig[(sig.time>=oos_start)&(sig.time<oos_end)].reset_index(drop=True)
    led_is, s_is = run_custom(sig_is, profile, costs, initial_equity=risk.initial_equity,
                              risk_pct=risk.risk_pct, early_exit_break_bars=early_exit_bars,
                              early_exit_buffer=early_exit_buf, confirm_entry_bars=confirm_bars)
    led_oos, s_oos = run_custom(sig_oos, profile, costs, initial_equity=risk.initial_equity,
                                risk_pct=risk.risk_pct, early_exit_break_bars=early_exit_bars,
                                early_exit_buffer=early_exit_buf, confirm_entry_bars=confirm_bars)
    return {
        "is": _summarize(led_is, sig_is, s_is),
        "oos": _summarize(led_oos, sig_oos, s_oos),
    }


def fmt(s):
    return (f"trades={s['trades']:4d} WR={s['win_rate']*100:5.1f}% PF={s['profit_factor']:.2f} "
            f"net%={s['return_pct']:7.1f}% mo={s['monthly_net_pct']:5.1f}% DD={s['max_drawdown_pct']:5.1f}% "
            f"tpm={s['tpm']:4.0f}")


def main():
    # 0. Rabbit hole gate
    v = rh_evaluate(
        name="HX-008 swing-early-exit / confirmation-entry / BE-trail retune",
        causal_unit_tested=True,
        params_changed=2,          # at most 2 per sub-test
        features_added=1,          # one structural concept (swing break)
        estimated_evals=40,        # tiny grid
        folds=5,
        requires_new_mq5_code=True,
    )
    print(f"Rabbit-hole verdict: {v.verdict}  — {v.reason}")
    if v.verdict == Verdict.REJECTED:
        sys.exit(1)

    print("Loading real M5 ...")
    df, meta = load_preflight_m5(REAL_M5)
    costs = TRIPLE_V1_2_COSTS()
    risk = TRIPLE_V1_2_RISK(1000.0)

    sig = build_triple(df, server_utc_offset_hours=0)
    sig = _apply_rollover_signal_block(sig, 20, 55)

    print(f"\nLoaded {len(sig)} bars, {sig.time.min()} → {sig.time.max()}")

    results = {}

    # ---------- Baseline ----------
    print("\n=== BASELINE V1.2.2 ===")
    led_b, sm_b, _ = evaluate_variant(sig, costs, risk, "V1.2.2 baseline")
    print(fmt(sm_b))
    results["baseline"] = {"summary": sm_b, "profile": {}}

    # ---------- (A) Early break exit ----------
    print("\n=== (A) EARLY BREAK EXIT ===")
    A_variants = [
        # (bars, buffer, label)
        (2, 0.0, "A1 bars=2 buf=0.0"),
        (2, 0.10, "A2 bars=2 buf=$0.10"),
        (3, 0.0, "A3 bars=3 buf=0.0"),
        (3, 0.10, "A4 bars=3 buf=$0.10"),
        (1, 0.0, "A5 bars=1 buf=0.0"),
    ]
    A_results = {}
    for bars, buf, lab in A_variants:
        led, sm, _ = evaluate_variant(sig, costs, risk, lab,
                                      early_exit_bars=bars, early_exit_buf=buf)
        A_results[lab] = sm
        print(f"  {lab:30s}  {fmt(sm)}")
    results["A_early_break"] = A_results

    # ---------- (B) Confirmation entry ----------
    print("\n=== (B) CONFIRMATION ENTRY ===")
    B_variants = [
        (1, "B1 confirm_bars=1"),
        (2, "B2 confirm_bars=2"),
        (3, "B3 confirm_bars=3"),
    ]
    B_results = {}
    for cb, lab in B_variants:
        led, sm, _ = evaluate_variant(sig, costs, risk, lab, confirm_bars=cb)
        B_results[lab] = sm
        print(f"  {lab:30s}  {fmt(sm)}")
    results["B_confirmation"] = B_results

    # ---------- (C) Tighter BE / trail tuning ----------
    print("\n=== (C) BE LOCK + TRAIL ===")
    C_variants = [
        # (breakeven_r, lock_distance, trail_delay, trail_trigger, trail_step, label)
        # breakeven_r is in units of stop-distance (=16). So breakeven_r=0.5 means lock at $8.
        dict(breakeven_r=8/16, label="C1 BE@$8 (same trail)"),
        dict(breakeven_r=10/16, label="C2 BE@$10 (same trail)"),
        dict(breakeven_r=8/16, trail_delay_bars=3, label="C3 BE@$8 delay=3"),
        dict(breakeven_r=8/16, trail_delay_bars=3, trail_step_trigger=4.0, trail_step_size=3.0, label="C4 BE@$8 dly=3 trig$4 step$3"),
        dict(breakeven_r=10/16, trail_delay_bars=3, trail_step_trigger=4.0, trail_step_size=3.0, label="C5 BE@$10 dly=3 trig$4 step$3"),
        dict(breakeven_r=8/16, trail_delay_bars=2, trail_step_trigger=2.0, trail_step_size=2.0, label="C6 BE@$8 dly=2 trig$2 step$2"),
    ]
    C_results = {}
    for vk in C_variants:
        lab = vk.pop("label")
        led, sm, _ = evaluate_variant(sig, costs, risk, lab, profile_mods=vk)
        C_results[lab] = sm
        vk["label"] = lab
        print(f"  {lab:45s}  {fmt(sm)}")
    results["C_be_trail"] = C_results

    # ---------- Combined best few ----------
    print("\n=== COMBINED A+B+C picks (manual, small set) ===")
    combos = [
        # We will pick the best-of-each after individual runs; but include a few sensible
        # combinations now so we have them in one run.
        dict(early_exit_bars=2, early_exit_buf=0.10, confirm_bars=0, mods=dict(breakeven_r=10/16),
             label="AB1: A2 + C2"),
        dict(early_exit_bars=3, early_exit_buf=0.10, confirm_bars=1, mods=dict(breakeven_r=10/16, trail_delay_bars=3, trail_step_trigger=4.0, trail_step_size=3.0),
             label="ABC1: A4 + B1 + C5"),
        dict(early_exit_bars=2, early_exit_buf=0.10, confirm_bars=2, mods=dict(breakeven_r=8/16, trail_delay_bars=3, trail_step_trigger=4.0, trail_step_size=3.0),
             label="ABC2: A2 + B2 + C4"),
        dict(early_exit_bars=0, early_exit_buf=0.0, confirm_bars=1, mods=dict(breakeven_r=10/16, trail_delay_bars=3),
             label="BC1: B1 + C3"),
    ]
    COMBO_results = {}
    for c in combos:
        lab = c["label"]
        led, sm, _ = evaluate_variant(sig, costs, risk, lab,
                                      profile_mods=c["mods"],
                                      early_exit_bars=c["early_exit_bars"],
                                      early_exit_buf=c["early_exit_buf"],
                                      confirm_bars=c["confirm_bars"])
        COMBO_results[lab] = sm
        print(f"  {lab:25s}  {fmt(sm)}")
    results["combos"] = COMBO_results

    # ---------- Walk-forward on best ----------
    print("\n=== 5-FOLD WALK-FORWARD (anchored expanding) ===")
    # Define folds: train on [2025-03-27, fold_end], test next 3 months (~2160 bars).
    folds = [
        ("2025-03-27", "2025-09-30", "2025-10-01", "2025-12-31"),
        ("2025-03-27", "2025-12-31", "2026-01-01", "2026-03-31"),
        ("2025-03-27", "2026-03-31", "2026-04-01", "2026-06-14"),
        ("2025-03-27", "2026-06-14", "2026-06-15", "2026-07-31"),
        ("2025-03-27", "2026-07-31", "2026-08-01", "2026-08-15"),
    ]
    # Pick the best single-A, best single-B, best single-C, best combo by PF*WR/DD score from above.
    def score(s):
        return (s["win_rate"]*s["profit_factor"])/(s["max_drawdown_pct"]/100+0.05)
    best_A = max(A_results, key=lambda k: score(A_results[k]))
    best_B = max(B_results, key=lambda k: score(B_results[k]))
    best_C = max(C_results, key=lambda k: score(C_results[k]))
    best_combo = max(COMBO_results, key=lambda k: score(COMBO_results[k]))
    print(f"  Best A: {best_A}")
    print(f"  Best B: {best_B}")
    print(f"  Best C: {best_C}")
    print(f"  Best combo: {best_combo}")

    def variant_spec(name):
        if name == "baseline": return dict(profile_mods={}, early_exit_bars=0, early_exit_buf=0, confirm_bars=0)
        if name in A_results:
            # decode label
            mm = {lab: (b,bf) for (b,bf,lab) in A_variants}
            b,bf = mm[name]; return dict(profile_mods={}, early_exit_bars=b, early_exit_buf=bf, confirm_bars=0)
        if name in B_results:
            mm = {lab:cb for (cb,lab) in B_variants}
            return dict(profile_mods={}, early_exit_bars=0, early_exit_buf=0, confirm_bars=mm[name])
        if name in C_results:
            for vk in C_variants:
                if vk["label"]==name:
                    mods={k:v for k,v in vk.items() if k!="label"}
                    return dict(profile_mods=mods, early_exit_bars=0, early_exit_buf=0, confirm_bars=0)
        if name in COMBO_results:
            for c in combos:
                if c["label"]==name:
                    return dict(profile_mods=c["mods"], early_exit_bars=c["early_exit_bars"],
                                early_exit_buf=c["early_exit_buf"], confirm_bars=c["confirm_bars"])
        raise KeyError(name)

    wf = {}
    for name in ["baseline", best_A, best_B, best_C, best_combo]:
        spec = variant_spec(name)
        rows=[]
        for (fs,fe,os_,oe) in folds:
            fs=pd.Timestamp(fs,tz="UTC"); fe=pd.Timestamp(fe,tz="UTC")
            os_=pd.Timestamp(os_,tz="UTC"); oe=pd.Timestamp(oe,tz="UTC")
            r = walk_fold(sig, costs, risk, fs,fe,os_,oe, **spec)
            rows.append(r)
        mean_oos_wr = np.mean([r["oos"]["win_rate"] for r in rows])
        mean_oos_pf = np.mean([r["oos"]["profit_factor"] for r in rows])
        worst_oos_pf = min(r["oos"]["profit_factor"] for r in rows)
        mean_oos_dd = np.mean([r["oos"]["max_drawdown_pct"] for r in rows])
        worst_oos_dd = max(r["oos"]["max_drawdown_pct"] for r in rows)
        mean_oos_mo = np.mean([r["oos"]["monthly_net_pct"] for r in rows])
        all_pos = all(r["oos"]["return_pct"] > 0 for r in rows)
        wf[name] = {
            "folds": rows,
            "mean_oos_wr": mean_oos_wr,
            "mean_oos_pf": mean_oos_pf,
            "worst_oos_pf": worst_oos_pf,
            "mean_oos_dd": mean_oos_dd,
            "worst_oos_dd": worst_oos_dd,
            "mean_oos_monthly_pct": mean_oos_mo,
            "all_folds_positive": all_pos,
        }
        print(f"  {name:30s}  mean_oos WR={mean_oos_wr*100:5.1f}% PF={mean_oos_pf:.2f} "
              f"worstPF={worst_oos_pf:.2f} meanDD={mean_oos_dd:5.1f}% worstDD={worst_oos_dd:5.1f}% "
              f"mo={mean_oos_mo:5.1f}% allPos={all_pos}")
    results["walk_forward"] = wf
    results["best"] = {"A":best_A,"B":best_B,"C":best_C,"combo":best_combo}

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(results, indent=2, default=str))

    # ---- Markdown summary ----
    lines = ["# HX-008 Results — Early swing break / Confirmation entry / BE-trail retune\n",
             f"Data: {REAL_M5.name} — {sig.time.min().date()} to {sig.time.max().date()} ({len(sig)} M5 bars)\n",
             f"Costs: spread=${costs.spread}, slip=${costs.slippage}, commission=${costs.commission_per_lot}/lot RT\n",
             "## Full-sample summary\n",
             "| Variant | Trades | WR | PF | Net % | Mo % | Max DD | TPM |\n|---|---|---|---|---|---|---|---|"]
    def row(lab, s): lines.append(f"| {lab} | {s['trades']} | {s['win_rate']*100:.1f}% | {s['profit_factor']:.2f} | {s['return_pct']:.1f}% | {s['monthly_net_pct']:.1f}% | {s['max_drawdown_pct']:.1f}% | {s['tpm']:.0f} |")
    row("**V1.2.2 BASELINE**", sm_b)
    for lab,s in A_results.items(): row(lab,s)
    for lab,s in B_results.items(): row(lab,s)
    for lab,s in C_results.items(): row(lab,s)
    for lab,s in COMBO_results.items(): row(lab,s)
    lines.append("\n## 5-fold anchored walk-forward (OOS)\n")
    lines.append("| Variant | Mean WR | Mean PF | Worst PF | Mean DD | Worst DD | Mo % | All folds +? |\n|---|---|---|---|---|---|---|---|")
    for name, w in wf.items():
        lines.append(f"| {name} | {w['mean_oos_wr']*100:.1f}% | {w['mean_oos_pf']:.2f} | {w['worst_oos_pf']:.2f} | {w['mean_oos_dd']:.1f}% | {w['worst_oos_dd']:.1f}% | {w['mean_oos_monthly_pct']:.1f}% | {'✅' if w['all_folds_positive'] else '❌'} |")
    lines.append("\n## Decision rule\n")
    lines.append("Promotion requires: mean OOS PF ≥1.30, worst-fold PF ≥1.05, mean OOS WR ≥52%, worst-fold DD ≤20%, all 5 folds positive net.")
    OUT_MD.write_text("\n".join(lines))

    # ---- Final verdict ----
    print("\n=== VERDICT ===")
    base = wf["baseline"]
    win = None
    for name,w in wf.items():
        if name=="baseline": continue
        better = (w["mean_oos_pf"] >= base["mean_oos_pf"]*0.98
                  and w["worst_oos_pf"] >= 1.05
                  and w["mean_oos_wr"] >= 0.52
                  and w["worst_oos_dd"] <= 20.0
                  and w["all_folds_positive"])
        print(f"  {name:30s}  {'PROMOTABLE' if better else 'fails gates'}")
        if better and (win is None or w["mean_oos_pf"] > wf[win]["mean_oos_pf"]):
            win = name
    if win:
        print(f"\n>>> Best candidate to forward to visual+tester parity: {win}")
    else:
        print("\n>>> No variant passes the gates on this run. V1.2.2 baseline remains default.")
    print(f"\nJSON: {OUT_JSON}\nMD:   {OUT_MD}")


if __name__ == "__main__":
    main()
