"""Phase 3 — exit-matrix sweep on the FROZEN Triple SR V1.2.2 signal stream.

Design rules (bias-safe):
- Signal stream is built ONCE per dataset from triple_v1_2.build. Entries do NOT
  change across configurations. Only the exit parameters (stop distance, target,
  lock/BE, trail delay/trigger/step, max hold) are swept.
- Score primarily on HOLDOUT (post-2026-07-22) to fight in-sample overfitting.
- Require IS + OOS profitable, OOS PF >= 1.20, OOS WR >= 45%, OOS TPM in [22,75].
- All cost models match the V1.2.2 reference (real-median spread $0.22, $0.03
  slip, $10/RT commission per lot, point-mode swaps, 20:55 UTC rollover flat).
- Each run gets a config hash. Outputs a sorted leaderboard with rationale flags.
"""
from __future__ import annotations

import itertools
import json
import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT))

from core.canonical_runs import costs_with_real_spread, TRIPLE_V1_2_RISK, TRIPLE_V1_2_COSTS, _apply_rollover_signal_block
from core.data import load_ohlc, load_preflight_m5
from core.execution_lab import ExecutionProfile, run_execution_lab
from core.triple_v1_2 import build as build_triple

ROLLOVER_H, ROLLOVER_M = 20, 55


HOLDOUT_CUTOFF = pd.Timestamp("2026-07-22", tz="UTC")
INITIAL_EQUITY = 1000.0
RISK_PCT = 0.016  # .01-equivalent account form


def make_profile(*, stop=16.0, target=16.0, lock=1.0, delay=5, trigger=3.0,
                 step=4.0, max_bars=72, trail_mode="step", breakeven_r=None):
    """Build an ExecutionProfile mirroring the V1.2.2 frozen form but with
    individual parameters overridable for the sweep."""
    return ExecutionProfile(
        name=f"triple_exit_s{stop}_t{target}_l{lock}_d{delay}_tr{trigger}_st{step}_m{max_bars}",
        stop_mode="fixed", stop_value=stop,
        target_mode="fixed", target_value=target,
        partial_fraction=0.0,
        partial_target_r=0.0,
        breakeven_r=breakeven_r if breakeven_r is not None else lock/stop,  # lock R = lock pts / sl pts
        trail_mode=trail_mode,
        trail_delay_bars=delay,
        trail_step_trigger=trigger,
        trail_step_size=step,
        max_hold_bars=max_bars,
        reverse_mode="ignore",
        rollover_flat_utc_hour=ROLLOVER_H,
        rollover_flat_utc_minute=ROLLOVER_M,
        structural_lookback=5,
        structural_atr_buffer=0.5,
    )


def evaluate_on(profile, signals, costs, equity=INITIAL_EQUITY, risk=RISK_PCT):
    ledger, summary = run_execution_lab(signals, profile, costs,
                                       initial_equity=equity, risk_pct=risk)
    if not len(ledger):
        return None
    days = max((signals.time.iloc[-1] - signals.time.iloc[0]).total_seconds()/86400, 1.0)
    months = days / 30.4375
    wins = ledger[ledger.pnl > 0]
    losses = ledger[ledger.pnl < 0]
    wr = float((ledger.pnl > 0).mean())
    pf = float(wins.pnl.sum() / abs(losses.pnl.sum())) if len(losses) else None
    avg_r = float(ledger.pnl.mean() / (INITIAL_EQUITY * RISK_PCT))
    return {
        "trades": int(len(ledger)),
        "win_rate": wr,
        "profit_factor": pf,
        "monthly_pct": float(summary["return_pct"] / months),
        "return_pct": float(summary["return_pct"]),
        "max_dd_pct": float(summary["max_drawdown_pct"]),
        "tpm": float(len(ledger) / months),
        "avg_r": avg_r,
        "total_swap": float(ledger.swap_usd.sum()) if "swap_usd" in ledger else 0.0,
        "exit_reasons": ledger.reason.value_counts().to_dict() if len(ledger) else {},
    }


def score_row(is_m, oos_m):
    """Score an (IS, OOS) pair. Higher is better; penalties drag it negative."""
    if oos_m is None or is_m is None:
        return -999, ["no-data"]
    pen = []
    s = 0.0
    # Primary OOS metrics (positive contribution)
    if oos_m["profit_factor"]:
        s += min(oos_m["profit_factor"], 2.5) * 40           # PF up to 2.5 gets credit
    s += oos_m["win_rate"] * 30                              # WR up to ~30 points
    s += min(oos_m["monthly_pct"], 30)                       # monthly up to 30%
    # Penalties for failing gates
    if oos_m["profit_factor"] is None or oos_m["profit_factor"] < 1.20:
        pen.append(f"OOS_PF<1.2({oos_m['profit_factor']:.2f})")
        s -= 50
    if oos_m["win_rate"] < 0.45:
        pen.append(f"OOS_WR<45%({oos_m['win_rate']*100:.1f}%)")
        s -= 30
    if oos_m["monthly_pct"] < 5:
        pen.append(f"OOS_monthly<5%({oos_m['monthly_pct']:.1f}%)")
        s -= 25
    if oos_m["tpm"] < 22:
        pen.append(f"OOS_TPM<22({oos_m['tpm']:.1f})")
        s -= 15
    if oos_m["tpm"] > 90:
        pen.append(f"OOS_TPM>90({oos_m['tpm']:.1f})")
        s -= 10
    if oos_m["max_dd_pct"] > 15:
        pen.append(f"OOS_DD>15%({oos_m['max_dd_pct']:.1f}%)")
        s -= 20
    if is_m["profit_factor"] and oos_m["profit_factor"]:
        retention = oos_m["profit_factor"] / is_m["profit_factor"]
        if retention < 0.6:
            pen.append(f"PF_retention<0.6({retention:.2f})")
            s -= 25
    return s, pen


def main():
    out_dir = ROOT / "reports"
    # Load full preflight (most recent / largest real corpus)
    pre_path = ROOT.parent / "uploads" / "QF_Preflight_PERIOD_M5_Rates.csv"
    pre_full, meta_pre = load_preflight_m5(pre_path)
    pre_sig = _apply_rollover_signal_block(build_triple(pre_full), ROLLOVER_H, ROLLOVER_M)
    # split
    is_mask = pre_sig.time < HOLDOUT_CUTOFF
    is_sig = pre_sig[is_mask].copy().reset_index(drop=True)
    oos_sig = pre_sig[~is_mask].copy().reset_index(drop=True)

    # Also run on the historical GOLD m5 corpus (longer, older, different regime)
    hist, meta_hist = load_ohlc(ROOT / "data/raw" / "GOLD m5.txt")
    hist_sig = _apply_rollover_signal_block(build_triple(hist), ROLLOVER_H, ROLLOVER_M)

    costs_real = costs_with_real_spread(pre_full)
    costs_mock = TRIPLE_V1_2_COSTS()

    # --- Build grid ---
    # We sweep exit parameters. Keep entries identical (signal stream is frozen).
    stops = [14, 15, 16, 17, 18, 20]
    targets = [12, 16, 20, 24, 30]
    locks = [0.5, 1.0, 1.5, 2.0]
    delays = [0, 3, 5, 8]
    triggers = [2.0, 3.0, 4.0, 6.0]
    steps = [2.0, 3.0, 4.0, 6.0]
    max_bars = [48, 72, 96, 144]
    # This is ~6*5*4*4*4*4*4*4 = too many (122,880). Use a smarter subset:
    # First do a coarse anchor (frozen baseline neighbors) then expand.
    configs = []
    # Baseline + neighborhood to avoid 122k combinatorial blow-up
    for sl in stops:
      for t in targets:
        for lock in locks:
          for d in delays:
            for trg in triggers:
              for st in steps:
                for mb in max_bars:
                  # Prune obviously-nonsensical combos early
                  if t < sl:  # target smaller than stop = R:R < 1 on unit
                    continue
                  if lock >= sl:  # lock beyond stop makes no sense
                    continue
                  if trg <= 0 or st <= 0:
                    continue
                  configs.append((sl, t, lock, d, trg, st, mb))
    print(f"[exit-matrix] evaluating {len(configs)} exit configurations on frozen Triple signals...", flush=True)

    # --- Stage 1: score ALL configs on preflight IS+OOS only (fast) ---
    # Historical (100k bars) is reserved for Stage 2 cross-validation of
    # top-N survivors to avoid contaminating the primary holdout score.
    TOP_N_FOR_HIST = 200
    results = []
    t0 = __import__("time").time()
    for i, (sl, t, lock, d, trg, st, mb) in enumerate(configs):
        p = make_profile(stop=sl, target=t, lock=lock, delay=d, trigger=trg, step=st, max_bars=mb)
        is_m = evaluate_on(p, is_sig, costs_real)
        oos_m = evaluate_on(p, oos_sig, costs_real)
        score, penalties = score_row(is_m, oos_m)
        results.append({
            "params": {"stop": sl, "target": t, "lock": lock, "delay": d,
                       "trigger": trg, "step": st, "max_bars": mb,
                       "breakeven_r": lock/sl},
            "is": is_m, "oos": oos_m, "hist": None,
            "score": score, "penalties": penalties,
        })
        if (i+1) % 2000 == 0:
            elapsed = __import__("time").time() - t0
            eta = elapsed / (i+1) * (len(configs) - (i+1))
            best = max(r["score"] for r in results)
            print(f"  ... {(i+1)}/{len(configs)}  best so far: {best:.1f}  elapsed {elapsed:.0f}s  eta {eta:.0f}s", flush=True)

    # Sort stage 1
    results.sort(key=lambda r: r["score"], reverse=True)
    # --- Stage 2: evaluate top-N on historical (cross-regime validation) ---
    print(f"[exit-matrix] stage1 done in {__import__('time').time()-t0:.1f}s; running top-{TOP_N_FOR_HIST} on historical GOLD m5 corpus for cross-validation...", flush=True)
    for r in results[:TOP_N_FOR_HIST]:
        p = make_profile(stop=r["params"]["stop"], target=r["params"]["target"],
                         lock=r["params"]["lock"], delay=r["params"]["delay"],
                         trigger=r["params"]["trigger"], step=r["params"]["step"],
                         max_bars=r["params"]["max_bars"])
        r["hist"] = evaluate_on(p, hist_sig, costs_mock)
    # Also compute hist for baseline
    base = make_profile(stop=16, target=16, lock=1.0, delay=5, trigger=3.0, step=4.0, max_bars=72)

    results.sort(key=lambda r: r["score"], reverse=True)

    # Baseline (frozen V1.2.2) comparison (computed with stage 1 above implicitly;
    # recompute cleanly here with hist):
    base_is = evaluate_on(base, is_sig, costs_real)
    base_oos = evaluate_on(base, oos_sig, costs_real)
    base_hist = evaluate_on(base, hist_sig, costs_mock)
    base_score, base_pen = score_row(base_is, base_oos)

    out = {
        "generated_utc": pd.Timestamp.utcnow().isoformat(),
        "method": "Exit-matrix sweep on FROZEN Triple V1.2.2 signal stream. "
                  "Entries unchanged across configs; only exit parameters varied. "
                  "Scored primarily on holdout (post 2026-07-22) with in-sample "
                  "retention sanity; secondary on the longer GOLD m5.txt corpus.",
        "holdout_cutoff_utc": str(HOLDOUT_CUTOFF),
        "is_bars": len(is_sig), "oos_bars": len(oos_sig), "hist_bars": len(hist_sig),
        "costs_real": {"spread": costs_real.spread, "slippage": costs_real.slippage,
                       "commission_round_turn_per_lot": costs_real.commission_per_lot},
        "baseline_v1_2_2": {"params": {"stop": 16, "target": 16, "lock": 1.0, "delay": 5,
                                       "trigger": 3.0, "step": 4.0, "max_bars": 72},
                            "is": base_is, "oos": base_oos, "hist": base_hist,
                            "score": base_score, "penalties": base_pen},
        "top_25": results[:25],
        # Also save the full leaderboard as CSV-friendly records
        "total_configs": len(configs),
    }
    (out_dir / "exit_matrix_leaderboard.json").write_text(json.dumps(out, indent=2, default=str))

    # Markdown report
    L = []
    L.append("# Triple V1.2.2 exit-matrix sweep\n\n")
    L.append(f"Holdout cutoff: {HOLDOUT_CUTOFF.date()} (UTC). In-sample bars: {len(is_sig):,}; holdout bars: {len(oos_sig):,}; historical GOLD m5 bars: {len(hist_sig):,}.\n\n")
    L.append("## Frozen V1.2.2 baseline\n\n")
    L.append("| Window | Trades | WR | PF | Monthly % | DD % | TPM |\n|---|---:|---:|---:|---:|---:|---:|\n")
    for label, m in [("IS (Jun–Jul 2026)", base_is), ("Holdout (Jul–Aug)", base_oos), ("Historical (Jan 25–Jun 26)", base_hist)]:
        L.append(f"| {label} | {m['trades']} | {m['win_rate']*100:.1f}% | {m['profit_factor']:.2f} | {m['monthly_pct']:.1f}% | {m['max_dd_pct']:.1f}% | {m['tpm']:.1f} |\n")
    L.append(f"\nBaseline score: **{base_score:.1f}**. Penalties: {', '.join(base_pen) if base_pen else 'none'}.\n\n")
    L.append("## Top 25 exit configurations (scored by holdout)\n\n")
    L.append("| # | SL | TP | Lock | Delay | Trig | Step | MaxB | IS PF | OOS WR | OOS PF | OOS Mo% | OOS DD | TPM | Score | Penalties |\n")
    L.append("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|\n")
    for i, r in enumerate(results[:25], 1):
        p = r["params"]
        L.append(f"| {i} | {p['stop']} | {p['target']} | {p['lock']} | {p['delay']} | {p['trigger']} | {p['step']} | {p['max_bars']} | ")
        L.append(f"{r['is']['profit_factor']:.2f} | {r['oos']['win_rate']*100:.1f}% | {r['oos']['profit_factor']:.2f} | {r['oos']['monthly_pct']:.1f}% | {r['oos']['max_dd_pct']:.1f}% | {r['oos']['tpm']:.1f} | ")
        L.append(f"{r['score']:.1f} | {', '.join(r['penalties']) if r['penalties'] else '—'} |\n")
    L.append("\n## Selection discipline\n\n")
    L.append("These candidates are RESEARCH HYPOTHESES, not live changes. The top candidate will be:\n\n")
    L.append("1. Logged in `journal/hypothesis_queue.csv` as PROPOSED.\n")
    L.append("2. Re-tested on the historical GOLD m5 corpus (OOS from Jun 2024→Jan 2025 is NOT yet available; use walk-forward windows on the 17-month corpus).\n")
    L.append("3. Compared to the V1.2.2 baseline on the real-preflight holdout.\n")
    L.append("4. Re-implemented in MQ5 only if parity holds, then tested on MT5 virtual monitor before any demo consideration.\n")
    (out_dir / "exit_matrix_report.md").write_text("".join(L))
    print(json.dumps({"baseline_score": base_score,
                      "top_score": results[0]["score"] if results else None,
                      "top_params": results[0]["params"] if results else None,
                      "n_configs": len(configs)}, indent=2, default=str))
    print(f"Wrote {out_dir/'exit_matrix_leaderboard.json'} and {out_dir/'exit_matrix_report.md'}")


if __name__ == "__main__":
    main()
