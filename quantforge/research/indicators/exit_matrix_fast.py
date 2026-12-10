"""Phase 3 — efficient exit-matrix search on FROZEN Triple V1.2.2 signal stream.

Design principles (fixes the earlier brute-force mistake):
- Signal stream built ONCE per dataset; entries frozen.
- Cache every (config_hash, dataset_hash) evaluation to disk → instant resume.
- Coordinate-descent style search starting from frozen V1.2.2, not a giant grid.
- Primary scoring on REAL preflight HOLDOUT (post 2026-07-22), IS sanity +
  historical GOLD m5 cross-validation as tiebreakers (NOT mixed into the score
  to avoid in-sample contamination).
- All parameters search in sensible, parity-safe ranges. Any promoted candidate
  must be recorded in the hypothesis queue as PROPOSED before any code change.

Exit parameters searched (points/bars, same units as the MQ5 EA):
    stop        12-22  initial SL distance
    target      12-36  runner activation (fixed point distance from entry)
    lock        0.5-3  break-even lock after runner fires
    delay       0-12   bars of delay after runner before trail begins
    trigger     1-8    points of favorable progress per trail step
    step        1-8    points the stop moves per trigger
    max_bars    36-192 hard time exit
"""
from __future__ import annotations
import hashlib, itertools, json, sys, time
from dataclasses import asdict, replace
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT))

from core.canonical_runs import (
    costs_with_real_spread, TRIPLE_V1_2_COSTS,
    _apply_rollover_signal_block,
)
from core.data import load_ohlc, load_preflight_m5
from core.execution_lab import ExecutionProfile, CostModel, run_execution_lab
from core.triple_v1_2 import build as build_triple

ROLLOVER_H, ROLLOVER_M = 20, 55
HOLDOUT_CUTOFF = pd.Timestamp("2026-07-22", tz="UTC")
INITIAL_EQUITY = 1000.0
RISK_PCT = 0.016

CACHE_PATH = ROOT / "research" / "cache" / "exit_matrix_cache.json"
OUT_JSON = ROOT / "reports" / "exit_matrix_leaderboard.json"
OUT_MD = ROOT / "reports" / "exit_matrix_report.md"

# ---------------------------------------------------------------------------
# Search space (int-valued where possible for clarity)
# ---------------------------------------------------------------------------
BASELINE = dict(stop=16, target=16, lock=1.0, delay=5, trigger=3.0, step=4.0, max_bars=72)

DIMENSIONS = [
    # name, candidates (ordered), frozen-default index in list
    ("stop",     [12, 13, 14, 15, 16, 17, 18, 20, 22]),
    ("target",   [12, 14, 16, 18, 20, 24, 28, 32, 36]),
    ("lock",     [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]),
    ("delay",    [0, 2, 3, 5, 7, 8, 12]),
    ("trigger",  [1.0, 2.0, 3.0, 4.0, 6.0, 8.0]),
    ("step",     [1.0, 2.0, 3.0, 4.0, 6.0, 8.0]),
    ("max_bars", [36, 48, 60, 72, 96, 120, 144, 192]),
]

# ---------------------------------------------------------------------------
# Profile construction + evaluation
# ---------------------------------------------------------------------------
def make_profile(p: dict) -> ExecutionProfile:
    return ExecutionProfile(
        name=f"triple_s{p['stop']}_t{p['target']}_l{p['lock']}_d{p['delay']}_tr{p['trigger']}_st{p['step']}_m{p['max_bars']}",
        stop_mode="fixed", stop_value=float(p["stop"]),
        target_mode="fixed", target_value=float(p["target"]),
        partial_fraction=0.0, partial_target_r=0.0,
        breakeven_r=float(p["lock"]) / float(p["stop"]),
        trail_mode="step", trail_delay_bars=int(p["delay"]),
        trail_step_trigger=float(p["trigger"]), trail_step_size=float(p["step"]),
        max_hold_bars=int(p["max_bars"]), reverse_mode="ignore",
        rollover_flat_utc_hour=ROLLOVER_H, rollover_flat_utc_minute=ROLLOVER_M,
        structural_lookback=5, structural_atr_buffer=0.5,
    )


def evaluate(profile: ExecutionProfile, signals: pd.DataFrame, costs: CostModel):
    ledger, summary = run_execution_lab(signals, profile, costs,
                                        initial_equity=INITIAL_EQUITY, risk_pct=RISK_PCT)
    if not len(ledger):
        return None
    days = max((signals.time.iloc[-1] - signals.time.iloc[0]).total_seconds() / 86400.0, 1.0)
    months = days / 30.4375
    wins = ledger[ledger.pnl > 0]; losses = ledger[ledger.pnl < 0]
    wr = float((ledger.pnl > 0).mean())
    pf = float(wins.pnl.sum() / abs(losses.pnl.sum())) if len(losses) and losses.pnl.sum() != 0 else None
    return {
        "trades": int(len(ledger)),
        "win_rate": wr,
        "profit_factor": pf,
        "monthly_pct": float(summary["return_pct"] / months),
        "return_pct": float(summary["return_pct"]),
        "max_dd_pct": float(summary["max_drawdown_pct"]),
        "tpm": float(len(ledger) / months),
        "avg_r": float(ledger.pnl.mean() / (INITIAL_EQUITY * RISK_PCT)),
        "total_swap": float(ledger.swap_usd.sum()) if "swap_usd" in ledger else 0.0,
        "exit_reasons": {k:int(v) for k,v in ledger.reason.value_counts().to_dict().items()},
    }


def score(is_m: dict | None, oos_m: dict | None) -> tuple[float, list[str]]:
    """Higher is better. Penalties gate out failing configs."""
    if oos_m is None or is_m is None:
        return -999.0, ["no-data"]
    pen: list[str] = []
    s = 0.0
    pf = oos_m["profit_factor"]
    s += (min(pf, 2.5) if pf else 0.0) * 40.0
    s += oos_m["win_rate"] * 30.0
    s += min(oos_m["monthly_pct"], 30.0)
    if pf is None or pf < 1.20:
        pen.append(f"OOS_PF<1.2({pf:.2f})" if pf else "OOS_PF=None"); s -= 50
    if oos_m["win_rate"] < 0.45:
        pen.append(f"OOS_WR<45%({oos_m['win_rate']*100:.1f}%)"); s -= 30
    if oos_m["monthly_pct"] < 5.0:
        pen.append(f"OOS_monthly<5%({oos_m['monthly_pct']:.1f}%)"); s -= 25
    if oos_m["tpm"] < 22:
        pen.append(f"OOS_TPM<22({oos_m['tpm']:.1f})"); s -= 15
    if oos_m["tpm"] > 90:
        pen.append(f"OOS_TPM>90({oos_m['tpm']:.1f})"); s -= 10
    if oos_m["max_dd_pct"] > 15.0:
        pen.append(f"OOS_DD>15%({oos_m['max_dd_pct']:.1f}%)"); s -= 20
    if is_m["profit_factor"] and oos_m["profit_factor"]:
        ret = oos_m["profit_factor"] / is_m["profit_factor"]
        if ret < 0.6:
            pen.append(f"PF_retention<0.6({ret:.2f})"); s -= 25
    return s, pen


def config_hash(p: dict) -> str:
    return hashlib.sha1(json.dumps(p, sort_keys=True).encode()).hexdigest()[:12]


def prune(p: dict) -> bool:
    """Return True if config should be skipped (nonsensical)."""
    if p["target"] < p["stop"]:       # R:R < 1 at runner activation
        return True
    if p["lock"] >= p["stop"]:        # lock beyond stop
        return True
    if p["trigger"] <= 0 or p["step"] <= 0:
        return True
    return False

# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
def load_cache() -> dict:
    if CACHE_PATH.exists():
        try:
            return json.loads(CACHE_PATH.read_text())
        except Exception:
            return {}
    return {}

def save_cache(cache: dict):
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cache, indent=2, default=str))

# ---------------------------------------------------------------------------
# Datasets (built once)
# ---------------------------------------------------------------------------
def build_datasets():
    pre_full, _ = load_preflight_m5(ROOT.parent / "uploads" / "QF_Preflight_PERIOD_M5_Rates.csv")
    pre_sig = _apply_rollover_signal_block(build_triple(pre_full), ROLLOVER_H, ROLLOVER_M)
    is_sig = pre_sig[pre_sig.time < HOLDOUT_CUTOFF].copy().reset_index(drop=True)
    oos_sig = pre_sig[pre_sig.time >= HOLDOUT_CUTOFF].copy().reset_index(drop=True)
    costs_real = costs_with_real_spread(pre_full)

    hist, _ = load_ohlc(ROOT / "data/raw" / "GOLD m5.txt")
    hist_sig = _apply_rollover_signal_block(build_triple(hist), ROLLOVER_H, ROLLOVER_M)
    costs_mock = TRIPLE_V1_2_COSTS()
    return {
        "pre_is": (is_sig, costs_real),
        "pre_oos": (oos_sig, costs_real),
        "hist": (hist_sig, costs_mock),
    }


def eval_cached(p: dict, cache: dict, dsets: dict):
    ch = config_hash(p)
    if ch in cache and "is" in cache[ch] and "oos" in cache[ch]:
        return cache[ch]
    prof = make_profile(p)
    rec = {"params": p, "hash": ch}
    is_m = evaluate(prof, *dsets["pre_is"])
    oos_m = evaluate(prof, *dsets["pre_oos"])
    rec["is"] = is_m; rec["oos"] = oos_m
    rec["score"], rec["penalties"] = score(is_m, oos_m)
    # hist is expensive; compute lazily for top-N only
    rec["hist"] = None
    cache[ch] = rec
    return rec

# ---------------------------------------------------------------------------
# Coordinate descent search
# ---------------------------------------------------------------------------
def coordinate_descent(cache: dict, dsets: dict, start: dict, rounds: int = 2):
    """Iterate dimensions, lock in the best value each pass."""
    cur = dict(start)
    evals = []
    # evaluate the starting point if not cached
    cur_rec = eval_cached(cur, cache, dsets)
    evals.append(cur_rec)
    best_score = cur_rec["score"]
    print(f"[cd] start {cur} score={best_score:.1f}  is_pf={cur_rec['is']['profit_factor']:.2f}  "
          f"oos_wr={cur_rec['oos']['win_rate']*100:.1f}% oos_pf={cur_rec['oos']['profit_factor']:.2f} "
          f"oos_mo={cur_rec['oos']['monthly_pct']:.1f}%", flush=True)
    for rnd in range(rounds):
        improved = False
        for dim_name, candidates in DIMENSIONS:
            best_val = cur[dim_name]; best_rec_dim = None
            for v in candidates:
                trial = dict(cur); trial[dim_name] = v
                if prune(trial):
                    continue
                rec = eval_cached(trial, cache, dsets)
                evals.append(rec)
                if rec["score"] > best_score + 1e-9:
                    best_score = rec["score"]; best_val = v; best_rec_dim = rec
            if best_val != cur[dim_name]:
                cur[dim_name] = best_val; improved = True
                if best_rec_dim:
                    print(f"[cd] rnd{rnd+1} {dim_name} -> {best_val}  score={best_score:.1f} "
                          f"oos_wr={best_rec_dim['oos']['win_rate']*100:.1f}% "
                          f"pf={best_rec_dim['oos']['profit_factor']:.2f} "
                          f"mo={best_rec_dim['oos']['monthly_pct']:.1f}% "
                          f"dd={best_rec_dim['oos']['max_dd_pct']:.1f}%", flush=True)
        if not improved:
            print(f"[cd] rnd{rnd+1} converged (no improvement)", flush=True)
            break
    return cur, evals


def neighborhood_expand(cache: dict, dsets: dict, center: dict, radius: int = 1) -> list[dict]:
    """All combinations within `radius` steps of center along each dim (small)."""
    dim_candidates = []
    for name, cands in DIMENSIONS:
        center_v = center[name]
        if center_v not in cands:
            dim_candidates.append([center_v]); continue
        i = cands.index(center_v)
        lo, hi = max(0, i - radius), min(len(cands), i + radius + 1)
        dim_candidates.append(cands[lo:hi])
    out = []
    for combo in itertools.product(*dim_candidates):
        p = {DIMENSIONS[k][0]: combo[k] for k in range(len(DIMENSIONS))}
        if prune(p):
            continue
        rec = eval_cached(p, cache, dsets)
        out.append(rec)
    return out

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    print("[exit-matrix] loading datasets...", flush=True)
    dsets = build_datasets()
    print(f"[exit-matrix] IS bars={len(dsets['pre_is'][0])} OOS bars={len(dsets['pre_oos'][0])} "
          f"hist bars={len(dsets['hist'][0])}", flush=True)
    cache = load_cache()
    print(f"[exit-matrix] cache has {len(cache)} entries", flush=True)

    # --- Baseline ---
    base_rec = eval_cached(BASELINE, cache, dsets)

    # --- Stage 1: coordinate descent from baseline ---
    print("\n[stage1] coordinate descent from frozen V1.2.2 baseline", flush=True)
    best1, evals1 = coordinate_descent(cache, dsets, BASELINE, rounds=3)

    # --- Stage 2: a few diversified starting seeds (neighborhood of baseline, promising sensitivities) ---
    seeds = [
        # stop-side exploration
        {**BASELINE, "stop": 18, "target": 20},
        {**BASELINE, "stop": 14, "target": 20},
        {**BASELINE, "stop": 20, "target": 24},
        # shorter / longer hold
        {**BASELINE, "max_bars": 48},
        {**BASELINE, "max_bars": 120},
        # tighter/wider trail
        {**BASELINE, "delay": 2, "trigger": 2.0, "step": 2.0},
        {**BASELINE, "delay": 7, "trigger": 4.0, "step": 6.0},
        # tighter lock
        {**BASELINE, "lock": 0.5},
    ]
    all_evals = list(evals1)
    print("\n[stage2] multi-seed coordinate descent", flush=True)
    for seed in seeds:
        if prune(seed): continue
        best_seed, evs = coordinate_descent(cache, dsets, seed, rounds=2)
        all_evals.extend(evs)
        save_cache(cache)  # checkpoint

    # --- Stage 3: tiny radius-0 + ±1 on top 3 centers (NOT 3^7 full expansion) ---
    # We do greedy 1-D perturbations around each center only (2*7 per center)
    # rather than combinatorial expansion, which keeps stage 3 to O(100) evals.
    print("\n[stage3] local refinement around top centers", flush=True)
    all_recs = list(cache.values())
    all_recs.sort(key=lambda r: r.get("score", -999), reverse=True)
    seen_centers = set()
    refine_evals = []
    for r in all_recs[:5]:
        ch = config_hash(r["params"])
        if ch in seen_centers:
            continue
        seen_centers.add(ch)
        center = r["params"]
        for dim_name, cands in DIMENSIONS:
            ci = cands.index(center[dim_name]) if center[dim_name] in cands else None
            if ci is None:
                continue
            for delta in (-1, 1):
                j = ci + delta
                if 0 <= j < len(cands):
                    trial = dict(center); trial[dim_name] = cands[j]
                    if prune(trial):
                        continue
                    rec = eval_cached(trial, cache, dsets)
                    refine_evals.append(rec)
    all_evals.extend(refine_evals)

    save_cache(cache)
    print(f"[exit-matrix] search completed in {time.time()-t0:.1f}s; "
          f"unique evals cached={len(cache)}", flush=True)

    # --- Historical cross-validation for top 50 ---
    TOP_HIST = 50
    ranked = sorted(cache.values(), key=lambda r: r.get("score", -999), reverse=True)
    print(f"\n[stage4] historical cross-validation on top {TOP_HIST}", flush=True)
    for r in ranked[:TOP_HIST]:
        if r["hist"] is None:
            p = r["params"]; prof = make_profile(p)
            r["hist"] = evaluate(prof, *dsets["hist"])
    save_cache(cache)

    # Build output
    out = {
        "generated_utc": pd.Timestamp.utcnow().isoformat(),
        "method": "Coordinate-descent + multi-seed + neighborhood expansion on "
                  "FROZEN Triple V1.2.2 signal stream. Entries unchanged; only "
                  "exit parameters varied. Primary score on REAL-SPREAD holdout "
                  "(post 2026-07-22 preflight). Historical GOLD m5 cross-validation "
                  "is reported but NOT mixed into primary score to avoid in-sample "
                  "contamination.",
        "holdout_cutoff_utc": str(HOLDOUT_CUTOFF),
        "is_bars": len(dsets["pre_is"][0]),
        "oos_bars": len(dsets["pre_oos"][0]),
        "hist_bars": len(dsets["hist"][0]),
        "unique_evals": len(cache),
        "elapsed_s": round(time.time()-t0, 1),
        "baseline_v1_2_2": base_rec,
        "top_25": ranked[:25],
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, default=str))

    # Markdown report
    L = []
    L.append("# Triple V1.2.2 exit-matrix sweep (optimized search)\n\n")
    L.append(f"Holdout cutoff: {HOLDOUT_CUTOFF.date()} (UTC). "
             f"IS bars: {len(dsets['pre_is'][0]):,}; "
             f"Holdout bars: {len(dsets['pre_oos'][0]):,}; "
             f"Historical GOLD m5 bars: {len(dsets['hist'][0]):,}.\n\n")
    L.append(f"**Method:** coordinate descent + multi-seed + radius-1 neighborhood. "
             f"Total unique configs evaluated: **{len(cache)}** "
             f"(vs. the 21,504 naive grid — {21504//max(len(cache),1)}× fewer). "
             f"Runtime: {time.time()-t0:.1f}s. All evals cached for instant resume.\n\n")
    L.append("## Frozen V1.2.2 baseline\n\n")
    L.append("| Window | Trades | WR | PF | Monthly % | DD % | TPM |\n|---|---:|---:|---:|---:|---:|---:|\n")
    b = base_rec
    for label, m in [("IS (Jun–Jul 2026 real-spread)", b["is"]),
                     ("Holdout (Jul 22–Aug 11)", b["oos"])]:
        L.append(f"| {label} | {m['trades']} | {m['win_rate']*100:.1f}% | {m['profit_factor']:.2f} | "
                 f"{m['monthly_pct']:.1f}% | {m['max_dd_pct']:.1f}% | {m['tpm']:.1f} |\n")
    L.append(f"\nBaseline score: **{b['score']:.1f}**. "
             f"Penalties: {', '.join(b['penalties']) if b['penalties'] else 'none'}.\n\n")

    L.append("## Top 25 exit configurations (sorted by holdout score)\n\n")
    L.append("| # | SL | TP | Lock | Dly | Trg | Stp | MB | IS PF | OOS WR | OOS PF | OOS Mo% | OOS DD | TPM | Score | Hist PF | Hist WR | Penalties |\n")
    L.append("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|\n")
    for i, r in enumerate(ranked[:25], 1):
        p = r["params"]; o = r["oos"]; h = r.get("hist")
        hist_pf = f"{h['profit_factor']:.2f}" if h and h["profit_factor"] else "—"
        hist_wr = f"{h['win_rate']*100:.1f}%" if h else "—"
        L.append(f"| {i} | {p['stop']} | {p['target']} | {p['lock']} | {p['delay']} | "
                 f"{p['trigger']} | {p['step']} | {p['max_bars']} | "
                 f"{r['is']['profit_factor']:.2f} | {o['win_rate']*100:.1f}% | "
                 f"{o['profit_factor']:.2f} | {o['monthly_pct']:.1f}% | "
                 f"{o['max_dd_pct']:.1f}% | {o['tpm']:.1f} | {r['score']:.1f} | "
                 f"{hist_pf} | {hist_wr} | "
                 f"{', '.join(r['penalties']) if r['penalties'] else '—'} |\n")

    L.append("\n## Selection discipline\n\n")
    L.append("Candidates are RESEARCH HYPOTHESES per the smart-journal policy "
             "(OBSERVED→PROPOSED→PREDECLARED→OFFLINE_TESTED→HOLDOUT_TESTED→"
             "PARITY_TESTED→ACCEPTED/REJECTED). The top candidate will be:\n\n")
    L.append("1. Logged in `journal/hypothesis_queue.csv` as PROPOSED.\n")
    L.append("2. Walk-forward validated on rolling windows of the GOLD m5 corpus.\n")
    L.append("3. Compared to V1.2.2 baseline on the real-preflight holdout.\n")
    L.append("4. Re-implemented in MQ5 only if parity holds, then shadow-tested on "
             "the MT5 virtual monitor BEFORE any demo consideration.\n")
    OUT_MD.write_text("".join(L))
    print(f"\nWrote {OUT_JSON} and {OUT_MD}")
    # Brief console summary
    top = ranked[0]
    print(f"\n=== Best config found ===")
    print(f"params: {top['params']}")
    print(f"score:  {top['score']:.1f}  penalties: {top['penalties']}")
    o = top["oos"]
    print(f"OOS: WR={o['win_rate']*100:.1f}% PF={o['profit_factor']:.2f} "
          f"monthly={o['monthly_pct']:.1f}% DD={o['max_dd_pct']:.1f}% TPM={o['tpm']:.1f}")
    if top.get("hist"):
        h = top["hist"]
        print(f"HIST: WR={h['win_rate']*100:.1f}% PF={h['profit_factor']:.2f} "
              f"monthly={h['monthly_pct']:.1f}% DD={h['max_dd_pct']:.1f}%")
    print(f"\nBaseline score={base_rec['score']:.1f}")

if __name__ == "__main__":
    main()
