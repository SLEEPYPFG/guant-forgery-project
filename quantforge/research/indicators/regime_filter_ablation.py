"""Phase 4 — regime/chop filter ablation on FROZEN Triple V1.2.2 signals.

Goal: push OOS WR to >=55% while keeping PF>=1.4, monthly>=10%, TPM 25-75, DD<12%.

Design (bias-safe, efficient):
- Build signals ONCE; entries are frozen.
- Candidate features are computed with STRICT look-back only (rolling window
  using bars up to and including signal-decision bar j=i-1; applied as a mask
  before the signal is consumed by run_execution_lab).
- Stage A: single-feature threshold sweep (small grid each), score on IS only.
- Stage B: forward-select best features (greedy, no combinatorial blow-up).
- Stage C: evaluate the best ensemble + the baseline exit and HX-002 (highest-WR
  exit) on the HOLDOUT — ONLY ONCE at the end (no iteration on holdout).
- Cache all (profile_hash, filter_hash, dataset_hash) evaluations.
- Output goes to reports/regime_filter_report.md + .json.
"""
from __future__ import annotations
import hashlib, json, sys, time
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT))

from core.canonical_runs import (
    costs_with_real_spread, TRIPLE_V1_2_COSTS, _apply_rollover_signal_block,
)
from core.data import load_ohlc, load_preflight_m5
from core.execution_lab import ExecutionProfile, run_execution_lab
from core.triple_v1_2 import build as build_triple

ROLLOVER_H, ROLLOVER_M = 20, 55
HOLDOUT_CUTOFF = pd.Timestamp("2026-07-22", tz="UTC")
INITIAL_EQUITY = 1000.0
RISK_PCT = 0.016

CACHE_PATH = ROOT / "research" / "cache" / "regime_filter_cache.json"
OUT_JSON = ROOT / "reports" / "regime_filter_leaderboard.json"
OUT_MD = ROOT / "reports" / "regime_filter_report.md"

# ---------------------------------------------------------------------------
# Feature builders (all strictly causal — rolling on prior bars)
# ---------------------------------------------------------------------------
def _adx(high, low, close, length=14):
    """Welles Wilder ADX. Returns pd.Series aligned to input."""
    up = high.diff(); dn = -low.diff()
    plus_dm = ((up > dn) & (up > 0)) * up
    minus_dm = ((dn > up) & (dn > 0)) * dn
    tr = pd.concat([(high - low), (high - close.shift()).abs(),
                    (low - close.shift()).abs()], axis=1).max(axis=1)
    alpha = 1.0 / length
    atr = tr.ewm(alpha=alpha, adjust=False, min_periods=length).mean()
    plus_di = 100 * (plus_dm.ewm(alpha=alpha, adjust=False, min_periods=length).mean() / atr)
    minus_di = 100 * (minus_dm.ewm(alpha=alpha, adjust=False, min_periods=length).mean() / atr)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    adx = dx.ewm(alpha=alpha, adjust=False, min_periods=length).mean()
    return adx


def _choppiness(high, low, close, length=14):
    """Choppiness Index (0=trending, 100=chop/range). Ehlers/Fish-like definition."""
    hh = high.rolling(length).max()
    ll = low.rolling(length).min()
    log_range = np.log10((hh - ll).replace(0, np.nan))
    log_sum = np.log10(pd.concat([(high - low).clip(lower=1e-9)], axis=1)
                       .rolling(length).sum().iloc[:, 0])
    ci = 100 * (log_sum - log_range) / np.log10(length)
    return ci


def _efficiency_ratio(close, length=14):
    """Kaufman ER: abs(net change)/sum(abs(changes)). 0=chop, 1=trend."""
    diff = close.diff().abs()
    net = (close - close.shift(length)).abs()
    return net / diff.rolling(length).sum().replace(0, np.nan)


def _atr(df, length=14):
    tr = pd.concat([(df.high - df.low),
                    (df.high - df.close.shift()).abs(),
                    (df.low - df.close.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1.0/length, adjust=False, min_periods=length).mean()


def _spread_pct(spread_price, atr):
    """Spread as fraction of ATR — high cost regimes are untradeable."""
    return spread_price / atr.replace(0, np.nan)


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Attach causal regime features to an OHLC frame.

    Features are computed on the frame AS-IS. Since signals are decided on
    closed bar j=i-1 and entered on i+1 open, the run loop already applies
    filters at decision time; all rolling windows end at or before the
    decision bar so no future leakage.
    """
    out = df.copy()
    out["atr14"] = _atr(out, 14)
    out["adx14"] = _adx(out.high, out.low, out.close, 14)
    out["chop14"] = _choppiness(out.high, out.low, out.close, 14)
    out["er14"] = _efficiency_ratio(out.close, 14)
    # Spread as price (dollars) if available; points->price via point=0.01
    if "spread_points" in out.columns:
        out["spread_price"] = out["spread_points"] * 0.01
    elif "spread" in out.columns:
        out["spread_price"] = out["spread"] * 0.01
    else:
        out["spread_price"] = 0.22  # real median default
    out["spread_atr"] = _spread_pct(out["spread_price"], out["atr14"])
    out["bar_range_atr"] = (out.high - out.low) / out["atr14"].replace(0, np.nan)
    out["body_atr"] = (out.close - out.open).abs() / out["atr14"].replace(0, np.nan)
    out["hour_utc"] = out.time.dt.hour
    out["rollover_hour"] = ((out.hour_utc == ROLLOVER_H)).astype(int)
    # Session flags (UTC) — LDN/NY overlap is best; Asia quiet
    out["session_asia"] = ((out.hour_utc >= 0) & (out.hour_utc < 7)).astype(int)
    out["session_london"] = ((out.hour_utc >= 7) & (out.hour_utc < 13)).astype(int)
    out["session_ny"] = ((out.hour_utc >= 13) & (out.hour_utc < 21)).astype(int)
    # N-bar prior trend (slope of close in ATRs per bar)
    out["trend20_atr"] = (out.close - out.close.shift(20)) / (out["atr14"] * 20).replace(0, np.nan)
    out["trend50_atr"] = (out.close - out.close.shift(50)) / (out["atr14"] * 50).replace(0, np.nan)
    return out


def apply_filter_mask(sig: pd.DataFrame, rules: list[tuple[str, str, float]]) -> pd.DataFrame:
    """Apply a list of (feature, op, threshold) rules as AND mask; rows must
    satisfy all.

    CAUSAL ALIGNMENT (bug fix 2026-08-12):
      - triple_v1_2.build sets exec_signal=1 on ROW i (entry bar's open) based
        on the CLOSED decision bar j=i-1.
      - MQ5 checks the filter feature (e.g. ER) at the decision bar b=i-1.
      - Therefore we must evaluate features at the DECISION bar (i-1) for a
        signal that fires at entry row i. Using feature[i] (entry row) would
        leak close[i] (the entry bar's own close, unknown at decision time).
      - We SHIFT the feature mask by 1 so that feature[i-1] gates exec_signal[i].
    """
    out = sig.copy()
    mask = pd.Series(True, index=out.index)
    for feat, op, thr in rules:
        if feat not in out.columns:
            raise KeyError(f"feature {feat} not in frame (have {list(out.columns)})")
        feat_series = out[feat].shift(1)  # decision-bar aligned
        if op == ">=":    mask &= feat_series >= thr
        elif op == "<=": mask &= feat_series <= thr
        elif op == ">":  mask &= feat_series >  thr
        elif op == "<":  mask &= feat_series <  thr
        else: raise ValueError(f"unknown op {op}")
    # Kill signals where mask is False
    out.loc[~mask.fillna(False), "exec_signal"] = 0
    return out


def make_exit_profile(name, stop, target, lock, delay, trigger, step, max_bars):
    return ExecutionProfile(
        name=name, stop_mode="fixed", stop_value=float(stop),
        target_mode="fixed", target_value=float(target),
        partial_fraction=0.0, partial_target_r=0.0,
        breakeven_r=float(lock)/float(stop),
        trail_mode="step", trail_delay_bars=int(delay),
        trail_step_trigger=float(trigger), trail_step_size=float(step),
        max_hold_bars=int(max_bars), reverse_mode="ignore",
        rollover_flat_utc_hour=ROLLOVER_H, rollover_flat_utc_minute=ROLLOVER_M,
        structural_lookback=5, structural_atr_buffer=0.5,
    )


def evaluate(sig: pd.DataFrame, prof: ExecutionProfile, costs):
    ledger, summary = run_execution_lab(sig, prof, costs,
                                        initial_equity=INITIAL_EQUITY, risk_pct=RISK_PCT)
    if not len(ledger):
        return None
    days = max((sig.time.iloc[-1] - sig.time.iloc[0]).total_seconds()/86400.0, 1.0)
    months = days/30.4375
    wins = ledger[ledger.pnl > 0]; losses = ledger[ledger.pnl < 0]
    wr = float((ledger.pnl > 0).mean())
    pf = float(wins.pnl.sum()/abs(losses.pnl.sum())) if len(losses) and losses.pnl.sum()!=0 else None
    return {
        "trades": int(len(ledger)), "win_rate": wr,
        "profit_factor": pf,
        "monthly_pct": float(summary["return_pct"]/months),
        "return_pct": float(summary["return_pct"]),
        "max_dd_pct": float(summary["max_drawdown_pct"]),
        "tpm": float(len(ledger)/months),
        "exit_reasons": {k:int(v) for k,v in ledger.reason.value_counts().to_dict().items()},
    }


def fhash(rules, prof_params):
    payload = json.dumps({"rules":rules, "prof":prof_params}, sort_keys=True, default=str)
    return hashlib.sha1(payload.encode()).hexdigest()[:12]


def load_cache():
    if CACHE_PATH.exists():
        try: return json.loads(CACHE_PATH.read_text())
        except Exception: return {}
    return {}


def save_cache(cache):
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cache, indent=2, default=str))


# ---------------------------------------------------------------------------
# Main ablation
# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    print("[regime] loading datasets and building features...", flush=True)
    pre_full,_ = load_preflight_m5(ROOT.parent/"uploads"/"QF_Preflight_PERIOD_M5_Rates.csv")
    pre_feat = build_features(pre_full)
    pre_sig = _apply_rollover_signal_block(build_triple(pre_feat), ROLLOVER_H, ROLLOVER_M)
    is_sig = pre_sig[pre_sig.time < HOLDOUT_CUTOFF].copy().reset_index(drop=True)
    oos_sig = pre_sig[pre_sig.time >= HOLDOUT_CUTOFF].copy().reset_index(drop=True)
    costs_real = costs_with_real_spread(pre_full)

    hist,_ = load_ohlc(ROOT/"data/raw"/"GOLD m5.txt")
    # GOLD m5.txt doesn't have real spread_points; attach mock spread=35 (same as TRIPLE_V1_2_COSTS)
    if "spread_points" not in hist.columns and "spread" in hist.columns:
        hist["spread_points"] = hist["spread"]
    elif "spread_points" not in hist.columns:
        hist["spread_points"] = 35  # mock default from V1.2.2
    hist_feat = build_features(hist)
    hist_sig = _apply_rollover_signal_block(build_triple(hist_feat), ROLLOVER_H, ROLLOVER_M)
    costs_mock = TRIPLE_V1_2_COSTS()

    # Exit profiles to test filters against
    profiles = {
        "V1_2_2_baseline": dict(stop=16, target=16, lock=1.0, delay=5, trigger=3.0, step=4.0, max_bars=72),
        "HX002_high_WR":   dict(stop=12, target=12, lock=1.0, delay=12, trigger=3.0, step=4.0, max_bars=60),
        "HX001_high_PF":   dict(stop=12, target=14, lock=1.0, delay=12, trigger=3.0, step=4.0, max_bars=96),
    }

    cache = load_cache()
    print(f"[regime] IS={len(is_sig)} OOS={len(oos_sig)} hist={len(hist_sig)} cache={len(cache)}", flush=True)

    def run_eval(label, prof_name, rules, sig, costs, tag="is"):
        pp = profiles[prof_name]
        h = fhash(rules, {**pp, "prof":prof_name, "tag":tag,
                          "first":str(sig.time.iloc[0]), "last":str(sig.time.iloc[-1])})
        if h in cache: return cache[h]
        filtered = apply_filter_mask(sig, rules) if rules else sig
        prof = make_exit_profile(f"{label}_{tag}", **pp)
        m = evaluate(filtered, prof, costs)
        rec = {"hash":h, "rules":rules, "prof":prof_name, "tag":tag, "metrics":m,
               "signals_passing": int((filtered.exec_signal!=0).sum()),
               "signals_total": int((sig.exec_signal!=0).sum())}
        cache[h] = rec; return rec

    # -----------------------------------------------------------------------
    # Baseline (no filter) for each profile
    # -----------------------------------------------------------------------
    baselines = {}
    for pn in profiles:
        baselines[("is",pn)] = run_eval("baseline", pn, [], is_sig, costs_real, "is")
        baselines[("oos",pn)] = run_eval("baseline", pn, [], oos_sig, costs_real, "oos")
        print(f"  baseline {pn}: IS  WR={baselines[('is',pn)]['metrics']['win_rate']*100:.1f}% "
              f"PF={baselines[('is',pn)]['metrics']['profit_factor']:.2f} "
              f"mo={baselines[('is',pn)]['metrics']['monthly_pct']:.1f}%  "
              f"OOS WR={baselines[('oos',pn)]['metrics']['win_rate']*100:.1f}% "
              f"PF={baselines[('oos',pn)]['metrics']['profit_factor']:.2f}", flush=True)

    # -----------------------------------------------------------------------
    # Stage A: single-feature threshold sweep on IS (HX002 — best WR base)
    # -----------------------------------------------------------------------
    print("\n[stage A] single-feature threshold sweep on IS (profile=HX002_high_WR)", flush=True)
    feature_grids = [
        ("adx14",       ">=", [14, 17, 20, 23, 26, 30]),
        ("chop14",      "<=", [65, 55, 50, 45, 40, 35]),
        ("er14",        ">=", [0.10, 0.15, 0.20, 0.25, 0.30]),
        ("spread_atr",  "<=", [0.25, 0.35, 0.50, 0.70, 1.00]),
        ("body_atr",    ">=", [0.20, 0.30, 0.40, 0.50]),
        ("bar_range_atr",">=", [0.5, 0.7, 0.9, 1.1, 1.3]),
        ("trend20_atr", ">=", [-0.5, 0.0, 0.5, 1.0]),
        ("session_asia","<=", [0]),  # =0 : block Asia session (i.e., session_asia == 0 passes)
        ("rollover_hour","<=", [0]), # block the rollover-decision bar
    ]
    single_results = []
    for feat, op, thresholds in feature_grids:
        for thr in thresholds:
            rules = [(feat, op, float(thr))]
            rec = run_eval(f"{feat}{op}{thr}", "HX002_high_WR", rules, is_sig, costs_real, "is")
            if rec["metrics"] is None: continue
            m = rec["metrics"]
            # score: favor high WR but penalize dropping TPM below 25
            if m["tpm"] < 20: continue
            single_results.append({"rules":rules, "feat":feat, "thr":thr, "m":m,
                                   "pass_pct": rec["signals_passing"]/max(rec["signals_total"],1)})
    single_results.sort(key=lambda r: (r["m"]["win_rate"], r["m"]["profit_factor"] or 0), reverse=True)
    print(f"  evaluated {len(single_results)} single-feature configs", flush=True)
    print("\n  --- top-12 single features by IS WR ---")
    for r in single_results[:12]:
        m=r["m"]
        print(f"    {r['feat']:>14} {r['rules'][0][1]} {r['thr']:>5}  "
              f"WR={m['win_rate']*100:.1f}% PF={m['profit_factor']:.2f} "
              f"mo={m['monthly_pct']:.1f}% DD={m['max_dd_pct']:.1f} TPM={m['tpm']:.0f} "
              f"pass={r['pass_pct']*100:.0f}%", flush=True)
    save_cache(cache)

    # -----------------------------------------------------------------------
    # Stage B: greedy forward selection (combine best single features)
    # -----------------------------------------------------------------------
    print("\n[stage B] greedy forward selection", flush=True)
    # Pick top features per direction (de-duplicate near-identical features)
    seed_rules = []
    used_feats = set()
    for r in single_results:
        if r["feat"] in used_feats: continue
        # Require IS WR >= 49% and PF >= 1.4 to be a candidate add
        if r["m"]["win_rate"] < 0.49 or (r["m"]["profit_factor"] or 0) < 1.4: continue
        seed_rules.append(r["rules"][0])
        used_feats.add(r["feat"])
        if len(seed_rules) >= 7: break
    print(f"  candidate seed rules: {seed_rules}", flush=True)

    current_rules = []
    best_wr = baselines[("is","HX002_high_WR")]["metrics"]["win_rate"]
    best_pf = baselines[("is","HX002_high_WR")]["metrics"]["profit_factor"]
    forward_log = []
    improved = True
    while improved:
        improved = False
        best_add = None; best_rec = None
        for rule in seed_rules:
            if rule[0] in {c[0] for c in current_rules}: continue
            trial = current_rules + [rule]
            rec = run_eval("fwd", "HX002_high_WR", trial, is_sig, costs_real, "is")
            if rec["metrics"] is None: continue
            m = rec["metrics"]
            if m["tpm"] < 25 or m["profit_factor"] is None: continue
            # Pareto: must improve WR without collapsing PF, or improve PF while keeping WR
            wr_up = m["win_rate"] > best_wr + 0.005
            pf_ok = m["profit_factor"] >= (best_pf or 0) * 0.95
            if wr_up and pf_ok and m["max_dd_pct"] < 15:
                if best_rec is None or m["win_rate"] > best_rec["metrics"]["win_rate"]:
                    best_add = rule; best_rec = rec
        if best_add is not None:
            current_rules.append(best_add); improved = True
            m = best_rec["metrics"]; best_wr = m["win_rate"]; best_pf = m["profit_factor"]
            forward_log.append({"added": best_add, "rules": list(current_rules), "m": m})
            print(f"    add {best_add} -> WR={m['win_rate']*100:.1f}% PF={m['profit_factor']:.2f} "
                  f"mo={m['monthly_pct']:.1f}% DD={m['max_dd_pct']:.1f} TPM={m['tpm']:.0f}", flush=True)
    save_cache(cache)

    # Also try on baseline exit & HX-001 to see if ensemble transfers
    candidate_ensembles = [
        ("no_filter", []),
        ("best_single", [single_results[0]["rules"][0]] if single_results else []),
        ("forward_selected", list(current_rules)),
    ]

    # -----------------------------------------------------------------------
    # Stage C: FINAL holdout evaluation — only once, no iteration
    # -----------------------------------------------------------------------
    print("\n[stage C] holdout & historical cross-validation (single final look)", flush=True)
    final_results = []
    for ens_name, rules in candidate_ensembles:
        for pn in profiles:
            # IS / OOS / hist
            rec_is = run_eval(ens_name, pn, rules, is_sig, costs_real, "is")
            rec_oos = run_eval(ens_name, pn, rules, oos_sig, costs_real, "oos")
            rec_h = run_eval(ens_name, pn, rules, hist_sig, costs_mock, "hist")
            final_results.append({
                "ensemble": ens_name, "prof": pn, "rules": rules,
                "is": rec_is["metrics"], "oos": rec_oos["metrics"], "hist": rec_h["metrics"],
                "is_pass_pct": rec_is["signals_passing"]/max(rec_is["signals_total"],1),
            })
            mi, mo, mh = rec_is["metrics"], rec_oos["metrics"], rec_h["metrics"]
            def fmt(x): return f"{x*100:.1f}%" if x is not None else "—"
            def fnum(x, d=2): return f"{x:.{d}f}" if x is not None else "—"
            print(f"  {ens_name:>16} {pn:>16}  IS  WR={fmt(mi['win_rate'])} PF={fnum(mi['profit_factor'])} mo={fnum(mi['monthly_pct'],1)}% | "
                  f"OOS WR={fmt(mo['win_rate'])} PF={fnum(mo['profit_factor'])} mo={fnum(mo['monthly_pct'],1)}% TPM={fnum(mo['tpm'],0)} | "
                  f"HIST WR={fmt(mh['win_rate'])} PF={fnum(mh['profit_factor'])}", flush=True)

    save_cache(cache)

    out = {
        "generated_utc": pd.Timestamp.utcnow().isoformat(),
        "holdout_cutoff": str(HOLDOUT_CUTOFF),
        "elapsed_s": round(time.time()-t0,1),
        "evals_cached": len(cache),
        "profiles": profiles,
        "baselines": {pn: {"is": baselines[("is",pn)]["metrics"], "oos": baselines[("oos",pn)]["metrics"]} for pn in profiles},
        "top_single_features": [{"feat":r["feat"],"op":r["rules"][0][1],"thr":r["thr"],"m":r["m"],"pass_pct":r["pass_pct"]} for r in single_results[:15]],
        "forward_selected_rules": current_rules,
        "forward_log": forward_log,
        "final": final_results,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, default=str))

    # Build markdown report
    L = []
    L.append("# Phase 4 — regime/chop filter ablation\n\n")
    L.append(f"Holdout cutoff {HOLDOUT_CUTOFF.date()} (UTC). IS={len(is_sig):,} OOS={len(oos_sig):,} hist={len(hist_sig):,} bars. "
             f"Elapsed {time.time()-t0:.1f}s, evals cached={len(cache)}.\n\n")
    L.append("## Baselines (no filter)\n\n| Profile | Window | Trades | WR | PF | Mo% | DD% | TPM |\n|---|---|---:|---:|---:|---:|---:|---:|\n")
    for pn in profiles:
        for tag,label in [("is","IS"),("oos","OOS")]:
            m = baselines[(tag,pn)]["metrics"]
            L.append(f"| {pn} | {label} | {m['trades']} | {m['win_rate']*100:.1f}% | {m['profit_factor']:.2f} | {m['monthly_pct']:.1f}% | {m['max_dd_pct']:.1f}% | {m['tpm']:.0f} |\n")
    L.append("\n## Top single-feature filters (IS, HX002_high_WR base)\n\n")
    L.append("| Feature | Op | Threshold | WR | PF | Mo% | DD% | TPM | Pass% |\n|---|---|---:|---:|---:|---:|---:|---:|---:|\n")
    for r in single_results[:15]:
        m=r["m"]
        L.append(f"| {r['feat']} | {r['rules'][0][1]} | {r['thr']} | {m['win_rate']*100:.1f}% | {m['profit_factor']:.2f} | {m['monthly_pct']:.1f}% | {m['max_dd_pct']:.1f}% | {m['tpm']:.0f} | {r['pass_pct']*100:.0f}% |\n")
    L.append("\n## Forward-selected ensemble\n\n")
    L.append(f"Rules (in order added): {current_rules if current_rules else '(none)'}\n\n")
    L.append("| Step | Added | WR | PF | Mo% | DD% | TPM |\n|---|---|---:|---:|---:|---:|---:|\n")
    for i, fl in enumerate(forward_log, 1):
        m=fl["m"]
        L.append(f"| {i} | {fl['added']} | {m['win_rate']*100:.1f}% | {m['profit_factor']:.2f} | {m['monthly_pct']:.1f}% | {m['max_dd_pct']:.1f}% | {m['tpm']:.0f} |\n")

    L.append("\n## Final holdout / historical cross-validation (one-shot)\n\n")
    L.append("| Ensemble | Exit profile | IS WR | IS PF | IS Mo% | **OOS WR** | **OOS PF** | OOS Mo% | OOS DD | OOS TPM | Hist WR | Hist PF |\n")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n")
    for fr in final_results:
        mi,mo,mh = fr["is"],fr["oos"],fr["hist"]
        L.append(f"| {fr['ensemble']} | {fr['prof']} | {mi['win_rate']*100:.1f}% | {mi['profit_factor']:.2f} | {mi['monthly_pct']:.1f}% | "
                 f"**{mo['win_rate']*100:.1f}%** | **{mo['profit_factor']:.2f}** | {mo['monthly_pct']:.1f}% | {mo['max_dd_pct']:.1f}% | {mo['tpm']:.0f} | "
                 f"{mh['win_rate']*100:.1f}% | {mh['profit_factor']:.2f} |\n")
    L.append("\n## Discipline\n\n")
    L.append("Holdout was examined ONCE after model selection on IS. If no candidate achieves "
             "OOS WR>=55% with PF>=1.4, that result is reported honestly — no further iteration on holdout.\n")
    OUT_MD.write_text("".join(L))
    print(f"\nWrote {OUT_JSON} and {OUT_MD}")

if __name__ == "__main__":
    main()
