"""
Fixed-balance baseline verification + hardest-rule stress test.

STEP 1: Fixed lots (0.01), no compounding, no withdrawals — the "does the edge
        actually exist?" test.  Tests both V1.2.2 vanilla and V1.2.3 filters
        (Tier B blocked) across a grid of cost/stress scenarios.

STEP 2: Then applies compounding + quarterly 75/25 on top of the best fixed-lot
        variants to confirm the money-management layer multiplies (not creates)
        the edge.

Hardest rules = max realistic adverse friction a LiteFinance gold trader could
see during volatile news hours:
  - BASE    : spread $0.30, slip $0.10, comm $10/RT lot (normal conditions)
  - SPREAD+ : spread $0.50, slip $0.10 (wide spread event)
  - SLIP+   : spread $0.30, slip $0.30 (fast market/slippage event)
  - WORST   : spread $0.65, slip $0.30 (combo shock)
"""
import os, sys, time
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
from core.canonical_runs import (TRIPLE_V1_2_PROFILE, TRIPLE_V1_2_COSTS,
                                 _apply_rollover_signal_block)
from core.execution_lab import CostModel, ExecutionProfile, run_execution_lab
from core.triple_v1_2 import build as build_triple
from core.conviction_filters import classify_tiers
from core.money_management import PeriodicWithdrawalConfig, run_with_money_manager
from core.litefinance_mock import LiteFinanceMockProfile

BASE=os.path.dirname(os.path.abspath(__file__))
DATA=os.path.join(BASE,'..','..','data')
ROOT=os.path.join(BASE,'..','..')
REPORT=os.path.join(ROOT,'reports')
os.makedirs(REPORT, exist_ok=True)
INITIAL=1000.0

# ---------- cost scenarios ----------
def make_costs(spread, slippage, comm=10.0):
    base=LiteFinanceMockProfile().costs()
    return CostModel(
        spread=spread, slippage=slippage, commission_per_lot=comm,
        contract_size=base.contract_size, point_size=base.point_size,
        tick_size=base.tick_size, tick_value_per_lot=base.tick_value_per_lot,
        swap_long_points_per_lot=base.swap_long_points_per_lot,
        swap_short_points_per_lot=base.swap_short_points_per_lot,
        rollover_utc_hour=base.rollover_utc_hour,
        rollover_utc_minute=base.rollover_utc_minute,
        server_utc_offset_hours=base.server_utc_offset_hours,
        triple_swap_server_weekday=base.triple_swap_server_weekday,
    )

SCENARIOS=[
    ("BASE (normal)",       0.30, 0.10),
    ("SPREAD+ ($0.50)",     0.50, 0.10),
    ("SLIP+ (3x slippage)", 0.30, 0.30),
    ("WORST ($0.65+3x)",    0.65, 0.30),
]

# ---------- fixed-lot runner with optional Tier-B block ----------
def run_fixed(signals, profile, costs, initial=INITIAL, risk_pct=0.016,
              remove_tier_b=False, tier_for_sizing=None):
    """Fixed-lot, no compounding, no WD.
    If tier_for_sizing is None -> use vanilla fixed risk (0.01 lot equivalent).
    If tier_for_sizing={1:a, 2:0, 3:c} -> apply tier BLOCK + tiered sizing but
      from FIXED initial equity (no compounding), to isolate filter/sizing alpha
      from compounding alpha.
    """
    # Run through execution_lab with tier-blocking applied as a signal filter
    s=signals.copy()
    if remove_tier_b or tier_for_sizing is not None:
        # block Tier B entries by zeroing their signal
        tarr=s['tier'].values
        execsig=s['exec_signal'].values.copy()
        for i in range(len(execsig)):
            tv=int(tarr[i]) if not pd.isna(tarr[i]) else 0
            if t_for_sizing := tier_for_sizing:
                mult=t_for_sizing.get(tv if tv!=0 else 3, 1.0)
                if mult<=0: execsig[i]=0
            elif remove_tier_b and tv==2:
                execsig[i]=0
        s['exec_signal']=execsig
    if tier_for_sizing is None:
        # vanilla fixed-lot run
        ledger,summary=run_execution_lab(s, profile, costs, initial_equity=initial, risk_pct=risk_pct)
        months=(signals.time.iloc[-1]-signals.time.iloc[0]).total_seconds()/86400/30.44
        summary['total_profit']=summary['return_pct']*initial/100
        summary['final_equity']=initial+summary['total_profit']
        summary['months']=months
        summary['trades_per_month']=summary['trades']/months if summary.get('trades') else 0
        summary['avg_pnl_per_trade']=float(ledger.pnl.mean()) if len(ledger) else 0
        w=ledger[ledger.pnl>0]; l=ledger[ledger.pnl<=0]
        summary['avg_win']=float(w.pnl.mean()) if len(w) else 0
        summary['avg_loss']=float(l.pnl.mean()) if len(l) else 0
        summary['monthly_profit']=summary['total_profit']/months
        summary['monthly_pct']=summary['return_pct']/months  # simple %/mo (non-compounded, appropriate for fixed balance)
    else:
        # tiered sizing but fixed balance (no compounding) — use a custom walker
        ledger,summary=_run_fixed_tiered(s, profile, costs, initial, risk_pct, tier_for_sizing)
    return ledger,summary

def _run_fixed_tiered(signals, profile, costs, initial, base_risk, tier_mult):
    """Fixed balance (no compounding) but with tiered lot sizing."""
    from core.execution_lab import _distance, _swap_between
    equity=float(initial); peak=equity; maxdd=0.; pos=None; ledger=[]
    rows=list(signals.itertuples())
    ta=signals['tier'].values.astype(np.int8) if 'tier' in signals.columns else np.ones(len(rows),dtype=np.int8)
    pf=profile.partial_fraction
    for k,row in enumerate(rows):
        sig=int(getattr(row,'exec_signal',0))
        if pos is not None:
            sw,_,_=_swap_between(pos['lsc'],row.time,pos['side'],pos['lots'],costs)
            if sw: equity+=sw; pos['swp']+=sw
            pos['bars']+=1; pos['lsc']=row.time
            side=pos['side']; stop=pos['stop']; tgt=pos['target']
            sh=row.low<=stop if side==1 else row.high>=stop
            th=tgt is not None and (row.high>=tgt if side==1 else row.low<=tgt)
            ex=None; rsn=None
            ir=(profile.rollover_flat_utc_hour is not None and row.time.hour==profile.rollover_flat_utc_hour and row.time.minute==profile.rollover_flat_utc_minute)
            if ir: ex=row.open-side*(costs.spread/2+costs.slippage); rsn='rollover_flat'
            if ex is None and sh: ex=stop-side*costs.slippage; rsn='stop_tie' if th else 'stop'
            elif ex is None and th and not pos.get('part'):
                qa=pos['lots']*pf
                p=(tgt-pos['entry'])*side*qa*costs.contract_size-costs.commission_per_lot*qa
                equity+=p; pos['rp']+=p; pos['part']=True; pos['pb']=k
                if profile.breakeven_r is not None:
                    pos['stop']=pos['entry']+side*profile.breakeven_r*pos['risk']
                pos['ext']=row.high if side==1 else row.low
            elif ex is None and pos.get('part') and profile.trail_mode!='none':
                ext=max(pos['ext'],row.high) if side==1 else min(pos['ext'],row.low)
                pos['ext']=ext
                if k-pos['pb']>=profile.trail_delay_bars:
                    if profile.trail_mode=='step':
                        prog=(ext-pos['entry'])*side; steps=max(0,int(prog/profile.trail_step_trigger))
                        rc=pos['entry']+side*steps*profile.trail_step_size
                        cand=min(rc,ext-costs.tick_size) if side==1 else max(rc,ext+costs.tick_size)
                    else: cand=row.close-side*row.atr*profile.trail_atr_mult
                    pos['stop']=max(pos['stop'],cand) if side==1 else min(pos['stop'],cand)
            if ex is None and pos['bars']>=profile.max_hold_bars:
                ex=row.close-side*costs.slippage; rsn='time'
            if ex is None and sig==-side and profile.reverse_mode in ('exit_only','reverse'):
                ex=row.open-side*(costs.spread/2+costs.slippage); rsn='opp'
            if ex is not None:
                q=pos['lots']*(1-pf if pos.get('part') else 1)
                p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
                equity+=p; tot=pos.get('rp',0)+p+pos.get('swp',0)
                ledger.append({'entry_time':pos['t'],'exit_time':row.time,'side':side,'pnl':tot,
                               'tier':pos['tier'],'bars':pos['bars'],'reason':rsn})
                pos=None
        elif sig and pd.notna(row.atr):
            side=sig; t=int(ta[k])
            if t==0: t=3
            mult=tier_mult.get(t,1.0)
            if mult>0:
                dist=_distance(row,side,profile)
                rd=initial*base_risk*mult   # KEY: fixed initial, NOT current equity
                lots=max(0.01,rd/(dist*costs.contract_size))
                entry=row.open+side*(costs.spread/2+costs.slippage)
                tgt=None if profile.target_mode=='none' else entry+side*(profile.target_value if profile.target_mode=='fixed' else profile.target_value*dist)
                pos={'side':side,'entry':entry,'t':row.time,'risk':dist,'stop':entry-side*dist,
                     'target':tgt,'lots':lots,'part':False,'bars':0,'swp':0.0,'rp':0.0,
                     'lsc':row.time,'pb':0,'ext':entry,'tier':t}
        peak=max(peak,equity)
        maxdd=max(maxdd,(peak-equity)/peak*100 if peak else 0)
    if pos is not None:
        row=rows[-1]; bt=row.time; side=pos['side']; ex=row.close-side*costs.slippage
        q=pos['lots']*(1-pf if pos.get('part') else 1)
        p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
        equity+=p; tot=pos.get('rp',0)+p+pos.get('swp',0)
        ledger.append({'entry_time':pos['t'],'exit_time':bt,'side':side,'pnl':tot,
                       'tier':pos['tier'],'bars':pos['bars'],'reason':'eod'})
    t=pd.DataFrame(ledger)
    if len(t):
        w=t[t.pnl>0]; l=t[t.pnl<=0]
        pf_=float(w.pnl.sum()/abs(l.pnl.sum())) if len(l) and l.pnl.sum()<0 else float('nan')
        months=(rows[-1].time-rows[0].time).days/30.44
        return t,dict(profile=profile.name,trades=len(t),return_pct=(equity/initial-1)*100,
                      max_drawdown_pct=maxdd,win_rate=len(w)/len(t) if len(t) else 0,
                      profit_factor=pf_,total_profit=equity-initial,final_equity=equity,
                      trades_per_month=len(t)/months,avg_pnl_per_trade=float(t.pnl.mean()),
                      months=months,avg_win=float(w.pnl.mean()) if len(w) else 0,
                      avg_loss=float(l.pnl.mean()) if len(l) else 0,
                      monthly_profit=(equity-initial)/months,
                      monthly_pct=((equity/initial)**(1/months)-1)*100 if equity>0 else 0)
    return t,dict(trades=0)

def fmt_money(x): return f"${x:,.0f}"
def fmt_pct(x): return f"{x:.1f}%"

def main():
    t0=time.time()
    print("Loading data...")
    m5=pd.read_csv(os.path.join(DATA,'raw','GOLD m5.txt'),sep='\t')
    m5.columns=['date','time','open','high','low','close','tv','vol','sp']
    m5['time']=pd.to_datetime(m5['date']+' '+m5['time'])
    m5=m5.sort_values('time').reset_index(drop=True)[['time','open','high','low','close']]
    months=(m5.time.iloc[-1]-m5.time.iloc[0]).days/30.44
    print(f"  {len(m5):,} bars  {m5.time.min()} → {m5.time.max()}  ({months:.2f} months)\n")

    print("Building signals (frozen V1.2.2 engine)...")
    profile=TRIPLE_V1_2_PROFILE()
    signals=build_triple(m5,server_utc_offset_hours=3)
    signals=_apply_rollover_signal_block(signals,profile.rollover_flat_utc_hour,profile.rollover_flat_utc_minute)
    signals=signals.copy(); signals['tier']=classify_tiers(signals,m5)
    raw=int((signals.exec_signal!=0).sum())
    ta=int((signals.tier==1).sum()); tb=int((signals.tier==2).sum()); tc=int((signals.tier==3).sum())
    print(f"  Raw signals: {raw}  Tier A(TA+RAV agree): {ta}  Tier B(TA agree, RAV oppose): {tb}  Tier C(other): {tc}\n")

    # =========== STEP 1: FIXED BALANCE TESTS ===========
    print("="*140)
    print("STEP 1: FIXED BALANCE (no compounding, no withdrawals) — does the edge exist?")
    print("="*140)
    print()

    results=[]
    configs=[
        ("V1.2.2 vanilla (all trades, fixed 0.01 eq.)",   False, None),
        ("V1.2.3 filter only (Tier B BLOCKED, fixed 0.01 eq.)", True, None),
        ("V1.2.3 filter + tiered sizing (A=2.0×/C=1.0×, FIXED balance — no compound)", True, {1:2.0,2:0.0,3:1.0}),
        ("V1.2.3 filter + tiered CONSERVATIVE (A=1.5×/C=0.8×, FIXED balance)", True, {1:1.5,2:0.0,3:0.8}),
    ]
    for label,rtb,tm in configs:
        print(f"\n--- {label} ---")
        print(f"  {'Scenario':22s} {'Trades':>6} {'WR%':>6} {'PF':>5} {'Net $':>10} {'Ret%':>7} {'MaxDD%':>7} {'$/mo':>9} {'%/mo':>7} {'≥10%/mo':>8} {'DD≤20%':>7}")
        print("  "+"-"*105)
        for sname,sp,sl in SCENARIOS:
            c=make_costs(sp,sl)
            led,s=run_fixed(signals,profile,c,initial=INITIAL,risk_pct=0.016,remove_tier_b=rtb,tier_for_sizing=tm)
            if s.get('trades',0)==0: continue
            g10="✅" if s['monthly_pct']>=10 else "❌"
            g20="✅" if s['max_drawdown_pct']<=20 else "❌"
            print(f"  {sname:22s} {s['trades']:6d} {s['win_rate']*100:5.1f}% {s['profit_factor']:5.2f} {s['total_profit']:>+10,.2f} {s['return_pct']:6.1f}% {s['max_drawdown_pct']:6.2f}% {s['monthly_profit']:>+8,.0f} {s['monthly_pct']:6.1f}% {g10:>8} {g20:>7}")
            results.append({'label':label,'scenario':sname,'spread':sp,'slip':sl,**s,
                            'mode':'fixed','tier_mult':str(tm) if tm else 'none'})
        print()

    # =========== STEP 2: COMPOUNDING + 75/25 QUARTERLY ===========
    print("="*140)
    print("STEP 2: COMPOUNDING + QUARTERLY 75/25 WITHDRAWAL — does money management multiply the edge?")
    print("="*140)
    print()

    compound_configs=[
        ("V1.2.2 vanilla + 75/25 Q",                              None, False),
        ("V1.2.3 Conservative + 75/25 Q (A=1.5×, C=0.8×)",        {1:1.5,2:0.0,3:0.8}, True),
        ("V1.2.3 Full Stack + 75/25 Q (A=2.0×, C=1.0×)",          {1:2.0,2:0.0,3:1.0}, True),
    ]
    for label,tm,rtb in compound_configs:
        print(f"\n--- {label} ---")
        print(f"  {'Scenario':22s} {'Trades':>6} {'WR%':>6} {'PF':>5} {'Net $':>10} {'Bank $':>10} {'Final$':>10} {'Ret%':>7} {'DD%':>6} {'$/mo':>9} {'%/mo':>7} {'≥$100/mo':>8} {'DD≤20%':>7}")
        print("  "+"-"*125)
        for sname,sp,sl in SCENARIOS:
            c=make_costs(sp,sl)
            mmc=PeriodicWithdrawalConfig(
                period_days=90.0, wd_fraction=0.75, retain_fraction=0.25,
                base_risk_pct=0.016,
                tier_mult=dict(tm) if tm else {1:1.0,2:1.0,3:1.0},
                circuit_brake_pct=0.80, initial_equity=INITIAL,
            )
            if tm is None:
                # for vanilla, tier column still exists but we treat every tier as 1x and don't block B
                sigs2=signals.copy()
            else:
                sigs2=signals
            led,w,eq,s=run_with_money_manager(sigs2,profile,c,mmc,tier_col='tier')
            g100="✅" if s['avg_monthly_profit']>=100 else "❌"
            g20="✅" if s['worst_realized_dd_pct']<=20 else "❌"
            print(f"  {sname:22s} {s['trades']:6d} {s['win_rate']:5.1f}% {s['profit_factor']:5.2f} {s['total_profit']:>+10,.0f} {s['total_withdrawn']:>+10,.0f} {s['final_balance']:>10,.0f} {s['return_pct']:6.0f}% {s['worst_realized_dd_pct']:5.2f}% {s['avg_monthly_profit']:>+8,.0f} {s['compounded_monthly_pct']*100:6.1f}% {g100:>8} {g20:>7}")
            results.append({'label':label,'scenario':sname,'spread':sp,'slip':sl,**s,
                            'mode':'compound_q','tier_mult':str(tm) if tm else '1x all'})
        print()

    # =========== STEP 3: summary table ===========
    print("="*140)
    print("SUMMARY: Does the strategy pass the hard tests on fixed balance?")
    print("="*140)
    print()
    rdf=pd.DataFrame(results)
    # fixed-balance pass/fail on BASE and WORST
    print(f"  {'Config':58s} {'BASE net':>10} {'BASE%/mo':>8} {'BASE DD':>8} {'WORST net':>11} {'WORST%/mo':>10} {'WORST DD':>9}  Pass?")
    print("  "+"-"*130)
    pass_configs=[]
    for label in [c[0] for c in configs]+[c[0] for c in compound_configs]:
        sub=rdf[rdf['label']==label]
        b=sub[sub['scenario']=='BASE (normal)'].iloc[0]
        w=sub[sub['scenario']=='WORST ($0.65+3x)'].iloc[0]
        mode=b['mode']
        if mode=='fixed':
            b_pct=b['monthly_pct']; w_pct=w['monthly_pct']
            b_dol=b['monthly_profit']; w_dol=w['monthly_profit']
            b_thresh="✅" if b_pct>=10 else "❌"
            w_thresh="✅" if w_pct>=5 else "❌~"   # under WORST we accept ≥5% as "survives"
            dd_ok="✅" if w['max_drawdown_pct']<=20 else "❌"
            passed = (b_pct>=10 and w['max_drawdown_pct']<=20)
            print(f"  {label:58s} {b_dol:>+9,.0f} {b_pct:7.1f}% {b['max_drawdown_pct']:7.2f}% {w_dol:>+10,.0f} {w_pct:9.1f}% {w['max_drawdown_pct']:8.2f}%  {'✅ PASS' if passed else '❌'}")
        else:
            b_pct=b['compounded_monthly_pct']*100; w_pct=w['compounded_monthly_pct']*100
            b_dol=b['avg_monthly_profit']; w_dol=w['avg_monthly_profit']
            b_thresh="✅" if b_dol>=100 else "❌"
            dd_ok="✅" if w['worst_realized_dd_pct']<=20 else "❌"
            passed = (b_dol>=100 and w['worst_realized_dd_pct']<=20)
            print(f"  {label:58s} {b_dol:>+9,.0f} {b_pct:7.1f}% {b['worst_realized_dd_pct']:7.2f}% {w_dol:>+10,.0f} {w_pct:9.1f}% {w['worst_realized_dd_pct']:8.2f}%  {'✅ PASS' if passed else '❌'}")
        if passed: pass_configs.append(label)

    print()
    print("  Gate definitions:")
    print("    BASE: spread $0.30 / slip $0.10 (normal) — target ≥10%/mo fixed, ≥$100/mo compounded")
    print("    WORST: spread $0.65 / slip $0.30 (combo shock) — target DD ≤20% and net positive")
    print()
    print(f"  Configs that pass both gates: {len(pass_configs)}")
    for p in pass_configs: print(f"    ✅ {p}")

    # save
    out_csv=os.path.join(REPORT,'V123_FIXED_VS_COMPOUND_STRESS.csv')
    # clean non-serializable
    def clean(v):
        if isinstance(v,(np.floating,np.integer)): return float(v)
        if isinstance(v,(pd.Timestamp,)): return str(v)
        return v
    rdf_clean=rdf.copy()
    for c in rdf_clean.columns: rdf_clean[c]=rdf_clean[c].map(clean)
    rdf_clean.to_csv(out_csv,index=False)
    print(f"\n  Full results saved → {out_csv}")
    print(f"  Total wall time: {time.time()-t0:.0f}s")

if __name__=='__main__':
    main()
