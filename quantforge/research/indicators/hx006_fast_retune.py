"""HX-006 FAST corrected causal re-tune (~30 seconds).

Strategy: coordinate descent seeded from HX002 baseline (SL12/TP12/lock1/delay12/
trig3/step4/mb60) with corrected shift(1) ER filter. First scan ER threshold,
then SL (extended down to $4 per user "smaller swings" hypothesis), then TP,
delay, max_bars one dimension at a time. Top 5 go to holdout check.
"""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT))

from core.canonical_runs import (
    TRIPLE_V1_2_RISK, costs_with_real_spread, _apply_rollover_signal_block
)
from core.execution_lab import ExecutionProfile, run_execution_lab
from core.data import load_preflight_m5
from core.triple_v1_2 import build as build_triple
from core.indicators import attach_regime_features

ROLLOVER_H, ROLLOVER_M = 20, 55
HOLDOUT = pd.Timestamp("2026-07-22", tz="UTC")
EQ = 1000.0
RP = 0.016


def prof(p):
    return ExecutionProfile(
        name="x", stop_mode="fixed", stop_value=float(p["sl"]),
        target_mode="fixed", target_value=float(p["tp"]),
        partial_fraction=0.0, partial_target_r=0.0,
        breakeven_r=float(p["lock"])/float(p["sl"]),
        trail_mode="step", trail_delay_bars=int(p["delay"]),
        trail_step_trigger=float(p["trig"]), trail_step_size=float(p["step"]),
        max_hold_bars=int(p["mb"]), reverse_mode="ignore",
        rollover_flat_utc_hour=ROLLOVER_H, rollover_flat_utc_minute=ROLLOVER_M,
    )


def run_p(df, c, p, risk):
    df_f = attach_regime_features(df)
    s = build_triple(df_f)
    s = _apply_rollover_signal_block(s, ROLLOVER_H, ROLLOVER_M)
    if p["er"] is not None:
        d = s["er14"].shift(1)
        s.loc[d.fillna(-999) < p["er"], "exec_signal"] = 0
    led, sm = run_execution_lab(s, prof(p), c, initial_equity=EQ, risk_pct=RP)
    if not len(led): return None
    days = max((s.time.iloc[-1]-s.time.iloc[0]).total_seconds()/86400,1.)
    m = days/30.4375
    w=led[led.pnl>0]; l=led[led.pnl<0]
    wr=float((led.pnl>0).mean())
    pf=float(w.pnl.sum()/abs(l.pnl.sum())) if len(l) and l.pnl.sum()!=0 else None
    return dict(trades=len(led), wr=wr, pf=pf, mo=sm["return_pct"]/m,
                dd=sm["max_drawdown_pct"], tpm=len(led)/m,
                reasons={k:int(v) for k,v in led.reason.value_counts().to_dict().items()})


def score(r):
    if r is None or r["pf"] is None: return -999
    # Composite: reward PF/WR, penalize DD outside gate, reward TPM in range 30-70
    s = r["pf"]*30 + r["wr"]*60 + min(r["mo"],30)
    if r["pf"] < 1.3: s -= 30
    if r["wr"] < 0.50: s -= 20
    if r["mo"] < 10: s -= 25
    if r["dd"] > 15: s -= (r["dd"]-15)*2
    if r["tpm"] < 25: s -= 20
    if r["tpm"] > 80: s -= (r["tpm"]-80)*0.3
    return s


def main():
    t0 = time.time()
    df,_ = load_preflight_m5(ROOT/"data/preflight/QF_Preflight_PERIOD_M5_Rates.csv")
    df_is = df[df.time<HOLDOUT].reset_index(drop=True)
    df_oos = df[df.time>=HOLDOUT-pd.Timedelta(days=10)].reset_index(drop=True)
    c_is = costs_with_real_spread(df_is)
    c_oos = costs_with_real_spread(df_oos)
    risk = TRIPLE_V1_2_RISK(EQ)

    # Seed = HX002 with corrected ER (we already know ER=0.15 looks good)
    base = dict(sl=12,tp=12,lock=1.0,delay=12,trig=3.0,step=4.0,mb=60,er=0.15)

    def scan_dim(name, vals, cur):
        out = []
        for v in vals:
            p = dict(cur); p[name]=v
            r = run_p(df_is, c_is, p, risk)
            out.append((p, r, score(r)))
        out.sort(key=lambda x: -x[2])
        return out

    evals = 0
    print("Stage 0 — baselines (V1.2.2 no filter, buggy ER=0.20 for reference)")
    p_v122 = dict(sl=16,tp=16,lock=1.0,delay=5,trig=3.0,step=4.0,mb=72,er=None)
    r_b = run_p(df_is, c_is, p_v122, risk); evals+=1
    r_b_oos = run_p(df_oos, c_oos, p_v122, risk); evals+=1
    print(f"  V1.2.2 (no filter): IS WR={r_b['wr']*100:.1f}% PF={r_b['pf']:.2f} mo={r_b['mo']:.1f}%  "
          f"OOS WR={r_b_oos['wr']*100:.1f}% PF={r_b_oos['pf']:.2f} mo={r_b_oos['mo']:.1f}% DD={r_b_oos['dd']:.1f}% TPM={r_b_oos['tpm']:.0f}")

    # Stage 1: scan ER
    print("\nStage 1 — ER threshold (seeded at HX002 SL12/TP12/lock1/d12/t3/s4/mb60)")
    res = scan_dim("er", [None,0.08,0.10,0.12,0.15,0.18,0.20,0.22,0.25], base); evals+=len(res)
    best_er = res[0][0]["er"]
    for p,r,sc in res:
        tag = " <-- best" if p["er"]==best_er else ""
        print(f"  ER={str(p['er']):>4}: IS WR={r['wr']*100:5.1f}% PF={r['pf']:.2f} mo={r['mo']:5.1f}% DD={r['dd']:4.1f}% TPM={r['tpm']:3.0f}{tag}")
    cur = dict(res[0][0])

    # Stage 2: scan SL (user's smaller-swings idea — down to $4)
    print(f"\nStage 2 — SL (holding ER={best_er})")
    res = scan_dim("sl", [4,6,8,10,12,14,16,20], cur); evals+=len(res)
    best_sl = res[0][0]["sl"]
    for p,r,sc in res:
        tag = " <-- best" if p["sl"]==best_sl else ""
        print(f"  SL=${p['sl']:2.0f}: IS WR={r['wr']*100:5.1f}% PF={r['pf']:.2f} mo={r['mo']:5.1f}% DD={r['dd']:4.1f}% TPM={r['tpm']:3.0f}{tag}")
    cur = dict(res[0][0])

    # Stage 3: scan TP
    print(f"\nStage 3 — TP (holding SL=${best_sl}, ER={best_er})")
    tps = sorted(set([max(best_sl-4,4), best_sl-2, best_sl, best_sl+2, best_sl+4, best_sl+8, best_sl+12, best_sl*2]))
    res = scan_dim("tp", tps, cur); evals+=len(res)
    best_tp = res[0][0]["tp"]
    for p,r,sc in res:
        tag = " <-- best" if p["tp"]==best_tp else ""
        print(f"  TP=${p['tp']:4.1f}: IS WR={r['wr']*100:5.1f}% PF={r['pf']:.2f} mo={r['mo']:5.1f}% DD={r['dd']:4.1f}% TPM={r['tpm']:3.0f}{tag}")
    cur = dict(res[0][0])

    # Stage 4: lock
    print(f"\nStage 4 — lock (in dollars)")
    res = scan_dim("lock", [0.5,1.0,1.5,2.0,3.0], cur); evals+=len(res)
    cur = dict(res[0][0])
    best_lock = cur["lock"]
    for p,r,sc in res[:3]:
        print(f"  lock=${p['lock']:.1f}: IS WR={r['wr']*100:.1f}% PF={r['pf']:.2f} mo={r['mo']:.1f}%")

    # Stage 5: delay
    print("\nStage 5 — trail delay (bars after runner)")
    res = scan_dim("delay", [0,3,5,8,12,16], cur); evals+=len(res)
    cur = dict(res[0][0])
    best_delay = cur["delay"]

    # Stage 6: max_bars
    print("\nStage 6 — max hold bars")
    res = scan_dim("mb", [36,48,60,72,96,120], cur); evals+=len(res)
    cur = dict(res[0][0])
    best_mb = cur["mb"]

    # Stage 7: top 3 candidates (best IS + HX002 + V1.2.2+ER0.15) run on OOS
    print(f"\nStage 7 — HOLDOUT evaluation of top candidates (evals so far: {evals})")
    candidates = [
        ("V1.2.2 no filter (frozen)", p_v122),
        ("HX002 buggy baseline (ref)", dict(sl=12,tp=12,lock=1,delay=12,trig=3,step=4,mb=60,er=0.20)),
        ("CD-seed best IS", cur),
    ]
    # Add 2 runner-ups: best SL=8 if not selected, best ER=0.20
    if cur["sl"] not in (8,):
        candidates.append(("SL=8 variant", dict(sl=8,tp=cur["tp"],lock=cur["lock"],delay=cur["delay"],trig=3,step=4,mb=cur["mb"],er=cur["er"])))

    for name, p in candidates:
        r_is = run_p(df_is, c_is, p, risk); evals+=1
        r_oos = run_p(df_oos, c_oos, p, risk); evals+=1
        if r_is is None or r_oos is None: continue
        lots = EQ*RP/(p["sl"]*100)
        lots = max(0.01, round(int(lots/0.01)*0.01,2))
        passes = (r_oos["wr"]>=0.53 and r_oos["pf"]>=1.4 and r_oos["mo"]>=10 and r_oos["dd"]<=15 and 25<=r_oos["tpm"]<=80)
        print(f"\n  {name}")
        print(f"    params SL=${p['sl']} TP=${p['tp']} lock=${p['lock']} delay={p['delay']} mb={p['mb']} ER={p['er']}  ~{lots} lots")
        print(f"    IS:  WR={r_is['wr']*100:.1f}% PF={r_is['pf']:.2f} mo={r_is['mo']:.1f}% DD={r_is['dd']:.1f}% TPM={r_is['tpm']:.0f}")
        print(f"    OOS: WR={r_oos['wr']*100:.1f}% PF={r_oos['pf']:.2f} mo={r_oos['mo']:.1f}% DD={r_oos['dd']:.1f}% TPM={r_oos['tpm']:.0f}  {'PASS' if passes else 'FAIL'}")

    # Save
    out = {"causal":"shift(1)","evals":evals,"elapsed_s":time.time()-t0,
           "best_is":cur,"note":"Coordinate descent; single-split OOS (Jul22-Aug11); needs WF before promotion"}
    (ROOT/"reports/hx006_fast_retune.json").write_text(json.dumps(out,indent=2,default=str))
    print(f"\nDone in {time.time()-t0:.1f}s, {evals} evals")

if __name__ == "__main__":
    main()
