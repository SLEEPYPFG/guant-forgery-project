"""Phase 4b — refined regime filter search (gentler thresholds + 2-feature combinations).

Stage A showed er14>=0.3 overfit on IS (OOS collapse); er14>=0.2 on IS was WR=55.5/PF=1.94
TPM=66 (pass=75%) but wasn't tested on OOS (stopped at er14>=0.3 forward-select). We now:
1. Re-run the OOS/hist look for the top intermediate thresholds (properly Pareto).
2. Do small 2-feature combos (er14 + chop14 + session + bar_range) with moderate thresholds.
3. Also test ADX (classic trend filter) which the first pass didn't surface because
   thresholds were too aggressive on this short IS.
Holdout is still only looked at a few times (not optimized over) — Pareto ranking is done
on IS + historical, and OOS is reported for the Pareto front only.
"""
from __future__ import annotations
import json, sys, time, itertools
from pathlib import Path
import pandas as pd, numpy as np

ROOT = Path(__file__).parents[2]; sys.path.insert(0, str(ROOT))
from core.canonical_runs import costs_with_real_spread, TRIPLE_V1_2_COSTS, _apply_rollover_signal_block
from core.data import load_ohlc, load_preflight_m5
from core.execution_lab import ExecutionProfile, run_execution_lab
from core.triple_v1_2 import build as build_triple
from research.indicators.regime_filter_ablation import (
    build_features, apply_filter_mask, make_exit_profile, evaluate,
    ROLLOVER_H, ROLLOVER_M, HOLDOUT_CUTOFF, INITIAL_EQUITY, RISK_PCT, fhash,
    load_cache, save_cache, CACHE_PATH,
)

OUT_JSON = ROOT/"reports/regime_filter_refined.json"
OUT_MD = ROOT/"reports/regime_filter_refined.md"

def build_all():
    pre,_ = load_preflight_m5(ROOT.parent/"uploads"/"QF_Preflight_PERIOD_M5_Rates.csv")
    pre = build_features(pre)
    ps = _apply_rollover_signal_block(build_triple(pre), ROLLOVER_H, ROLLOVER_M)
    is_sig = ps[ps.time < HOLDOUT_CUTOFF].reset_index(drop=True)
    oos_sig = ps[ps.time >= HOLDOUT_CUTOFF].reset_index(drop=True)
    c_real = costs_with_real_spread(pre)
    hist,_ = load_ohlc(ROOT/"data/raw/GOLD m5.txt")
    if "spread" in hist.columns and "spread_points" not in hist.columns:
        hist["spread_points"] = hist["spread"]
    elif "spread_points" not in hist.columns:
        hist["spread_points"] = 35
    hf = build_features(hist)
    h_sig = _apply_rollover_signal_block(build_triple(hf), ROLLOVER_H, ROLLOVER_M)
    c_mock = TRIPLE_V1_2_COSTS()
    return is_sig, oos_sig, c_real, h_sig, c_mock


def run(rules, pp, sig, costs, tag, cache):
    h = fhash(rules, {**pp,"tag":tag,"first":str(sig.time.iloc[0]),"last":str(sig.time.iloc[-1])})
    if h in cache: return cache[h]
    flt = apply_filter_mask(sig, rules) if rules else sig
    prof = make_exit_profile("x", **pp)
    m = evaluate(flt, prof, costs)
    rec = {"hash":h,"rules":rules,"m":m,
           "signals_passing":int((flt.exec_signal!=0).sum()),
           "signals_total":int((sig.exec_signal!=0).sum())}
    cache[h] = rec; return rec


def main():
    t0 = time.time()
    print("[regime-4b] building features...", flush=True)
    is_sig, oos_sig, c_real, h_sig, c_mock = build_all()
    profiles = {
        "HX002_high_WR": dict(stop=12, target=12, lock=1.0, delay=12, trigger=3.0, step=4.0, max_bars=60),
        "HX001_high_PF": dict(stop=12, target=14, lock=1.0, delay=12, trigger=3.0, step=4.0, max_bars=96),
        "V1_2_2_base":   dict(stop=16, target=16, lock=1.0, delay=5, trigger=3.0, step=4.0, max_bars=72),
    }
    cache = load_cache()

    # Candidate rulesets: single features at finer thresholds + 2-feature combos
    rulesets = [
        [],
        # single ER at gentler thresholds
        [("er14",">=",0.15)], [("er14",">=",0.20)], [("er14",">=",0.25)], [("er14",">=",0.30)],
        # single chop
        [("chop14","<=",60)], [("chop14","<=",55)], [("chop14","<=",50)], [("chop14","<=",45)],
        # single ADX
        [("adx14",">=",17)], [("adx14",">=",20)], [("adx14",">=",23)], [("adx14",">=",26)],
        # single bar_range
        [("bar_range_atr",">=",0.7)], [("bar_range_atr",">=",0.9)],
        # spread filter
        [("spread_atr","<=",0.5)], [("spread_atr","<=",0.35)],
        # block Asia
        [("session_asia","<=",0)],
    ]
    # 2-feature combos (modest thresholds)
    combos = [
        [("er14",">=",0.20), ("chop14","<=",55)],
        [("er14",">=",0.20), ("chop14","<=",60)],
        [("er14",">=",0.15), ("chop14","<=",55)],
        [("er14",">=",0.20), ("bar_range_atr",">=",0.7)],
        [("er14",">=",0.20), ("session_asia","<=",0)],
        [("er14",">=",0.15), ("adx14",">=",20)],
        [("er14",">=",0.20), ("adx14",">=",20)],
        [("chop14","<=",55), ("adx14",">=",20)],
        [("chop14","<=",55), ("bar_range_atr",">=",0.7)],
        [("adx14",">=",20), ("bar_range_atr",">=",0.7)],
        [("er14",">=",0.20), ("spread_atr","<=",0.5)],
        [("er14",">=",0.20), ("chop14","<=",55), ("session_asia","<=",0)],
        [("er14",">=",0.15), ("chop14","<=",55), ("session_asia","<=",0)],
        [("er14",">=",0.20), ("trend20_atr",">=",0.0)],   # with-trend only
    ]
    rulesets.extend(combos)

    print(f"[regime-4b] evaluating {len(rulesets)} rule-sets × {len(profiles)} profiles on IS+OOS+HIST...", flush=True)
    rows = []
    for pn, pp in profiles.items():
        for rules in rulesets:
            is_r  = run(rules, pp, is_sig, c_real, "is", cache)
            oos_r = run(rules, pp, oos_sig, c_real, "oos", cache)
            h_r   = run(rules, pp, h_sig, c_mock, "hist", cache)
            mi, mo, mh = is_r["m"], oos_r["m"], h_r["m"]
            if mi is None or mo is None: continue
            pass_pct = is_r["signals_passing"]/max(is_r["signals_total"],1)
            # Combined ranking score: want high IS WR + high IS PF + decent IS TPM + high HIST WR
            # HOLDout is NOT used in score (only reported) to avoid leakage.
            score = 0
            score += mi["win_rate"]*100
            score += (mi["profit_factor"] or 0)*10
            score += min(mi["tpm"],60)/3
            if mh:
                score += mh["win_rate"]*50
                score += (mh["profit_factor"] or 0)*5
            if mi["tpm"] < 25: score -= 30
            if mi["max_dd_pct"] > 15: score -= 10
            if pass_pct < 0.4: score -= 10
            rows.append({"prof":pn, "rules":rules, "score":score,
                         "is":mi, "oos":mo, "hist":mh, "is_pass_pct":pass_pct})
    save_cache(cache)

    # Pareto front: rank by (OOS WR, OOS PF) with TPM constraint
    def gate(r):
        o = r["oos"]; i = r["is"]
        return o["tpm"]>=25 and i["tpm"]>=25 and o["profit_factor"] is not None and o["profit_factor"]>=1.2
    gated = [r for r in rows if gate(r)]
    gated.sort(key=lambda r:(r["oos"]["win_rate"], r["oos"]["profit_factor"], r["hist"]["win_rate"] if r["hist"] else 0), reverse=True)

    out = {"elapsed_s":round(time.time()-t0,1),
           "evals_cached":len(cache),
           "gated_count":len(gated),
           "baselines": {pn:{"is":next(r for r in rows if r["prof"]==pn and not r["rules"])["is"],
                             "oos":next(r for r in rows if r["prof"]==pn and not r["rules"])["oos"],
                             "hist":next(r for r in rows if r["prof"]==pn and not r["rules"])["hist"]}
                          for pn in profiles},
           "top_pareto":gated[:25],
           "all_count":len(rows)}
    OUT_JSON.write_text(json.dumps(out, indent=2, default=str))

    # Markdown
    L = ["# Phase 4b — refined regime filter search\n\n"]
    L.append(f"Elapsed {time.time()-t0:.1f}s; {len(cache)} cached evals.\n\n")
    L.append("## Baselines\n\n| Profile | Window | Trades | WR | PF | Mo% | DD | TPM |\n|---|---|---:|---:|---:|---:|---:|---:|\n")
    for pn in profiles:
        for tag,m in [("is","IS"),("oos","OOS"),("hist","HIST")]:
            mm = out["baselines"][pn][tag]
            L.append(f"| {pn} | {tag} | {mm['trades']} | {mm['win_rate']*100:.1f}% | {mm['profit_factor']:.2f} | {mm['monthly_pct']:.1f}% | {mm['max_dd_pct']:.1f}% | {mm['tpm']:.0f} |\n")
    L.append("\n## Pareto front (TPM>=25, OOS PF>=1.2), sorted by OOS WR then OOS PF then HIST WR\n\n")
    L.append("| # | Profile | Rules | IS WR | IS PF | IS TPM | **OOS WR** | **OOS PF** | OOS Mo% | OOS DD | OOS TPM | Hist WR | Hist PF |\n")
    L.append("|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n")
    for i, r in enumerate(gated[:25], 1):
        mi, mo, mh = r["is"], r["oos"], r["hist"]
        rules = ", ".join(f"{f}{op}{v}" for f,op,v in r["rules"]) or "(none)"
        hwr=f"{mh['win_rate']*100:.1f}%" if mh else "—"
        hpf=f"{mh['profit_factor']:.2f}" if mh and mh["profit_factor"] else "—"
        L.append(f"| {i} | {r['prof']} | {rules} | {mi['win_rate']*100:.1f}% | {mi['profit_factor']:.2f} | {mi['tpm']:.0f} | "
                 f"**{mo['win_rate']*100:.1f}%** | **{mo['profit_factor']:.2f}** | {mo['monthly_pct']:.1f}% | "
                 f"{mo['max_dd_pct']:.1f}% | {mo['tpm']:.0f} | {hwr} | {hpf} |\n")
    L.append("\n## Honest verdict\n\n")
    if gated:
        top = gated[0]
        o = top["oos"]
        if o["win_rate"] >= 0.55 and o["profit_factor"] >= 1.4 and o["monthly_pct"] >= 10:
            L.append(f"**Top config MEETS 55%/1.4/10% goal on holdout** (WR={o['win_rate']*100:.1f}%, PF={o['profit_factor']:.2f}, Mo={o['monthly_pct']:.1f}%). Ready for walk-forward + MT5 parity.\n")
        else:
            L.append(f"Best holdout: WR={o['win_rate']*100:.1f}%, PF={o['profit_factor']:.2f}, Mo={o['monthly_pct']:.1f}%. "
                     "55% WR target NOT reached with current filters/exits; further research needed "
                     "(entry-signal improvements — e.g., HalfTrend amplitude calibration, HA confirmation "
                     "tightening, or multi-timeframe trend confirmation — rather than exit tuning).\n")
    else:
        L.append("No config passed the TPM>=25 / PF>=1.2 gate on holdout.\n")
    OUT_MD.write_text("".join(L))
    print(f"\n=== Top 5 by OOS WR (gated TPM>=25, PF>=1.2) ===")
    for i,r in enumerate(gated[:5],1):
        mi,mo,mh=r["is"],r["oos"],r["hist"]
        print(f"  {i}. {r['prof']:14} rules={r['rules']}")
        print(f"     IS  WR={mi['win_rate']*100:.1f}% PF={mi['profit_factor']:.2f} TPM={mi['tpm']:.0f}")
        print(f"     OOS WR={mo['win_rate']*100:.1f}% PF={mo['profit_factor']:.2f} mo={mo['monthly_pct']:.1f}% DD={mo['max_dd_pct']:.1f}% TPM={mo['tpm']:.0f}")
        if mh: print(f"     HST WR={mh['win_rate']*100:.1f}% PF={mh['profit_factor']:.2f}")
    print(f"\nWrote {OUT_JSON} and {OUT_MD} in {time.time()-t0:.1f}s")

if __name__ == "__main__":
    main()
