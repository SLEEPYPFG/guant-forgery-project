"""
V1.2.3 Final Correct Simulator (v2 — fixed key bugs and MTM accounting).
"""
import os, sys, time, json
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
from core.canonical_runs import (TRIPLE_V1_2_COSTS, TRIPLE_V1_2_PROFILE,
                                 _apply_rollover_signal_block)
from core.triple_v1_2 import build as build_triple
from core.execution_lab import _distance, _swap_between
from research.srb.v123_combined_test import classify_tiers

BASE=os.path.dirname(os.path.abspath(__file__))
DATA=os.path.join(BASE,'..','..','data')

def simulate(signals_df, costs, profile, a_mult=1.0, c_mult=0.5,
             compound=True, quarterly_withdraw=True, base_risk_pct=0.016,
             initial_equity=1000.0, remove_tier_b=True, q_days=90):
    cash = float(initial_equity)
    base_eq = float(initial_equity)
    pos = None
    ledger = []
    withdrawals = []
    peak = cash
    maxdd = 0.0
    rows = list(signals_df.itertuples())
    tier_arr = signals_df['tier'].values.astype(np.int8)
    qdelta = pd.Timedelta(days=q_days)
    last_q_time = rows[0].time
    q_pending = False

    def eq_now(c, p, close):
        if p is None: return c
        qty = p['lots']*(1-profile.partial_fraction) if p['part'] else p['lots']
        return c + (close-p['entry'])*p['side']*qty*costs.contract_size

    for k,row in enumerate(rows):
        # Quarterly boundary
        if quarterly_withdraw and (row.time - last_q_time) >= qdelta:
            if pos is None:
                profit = cash - base_eq
                if profit > 0:
                    cash -= profit
                    withdrawals.append((row.time, profit))
                last_q_time = row.time; q_pending = False; peak = cash
            else:
                q_pending = True

        sig = int(getattr(row,'exec_signal',0))

        if pos is not None:
            sw,se,st = _swap_between(pos['lsc'],row.time,pos['side'],pos['lots'],costs)
            if sw: cash += sw; pos['swp'] += sw
            pos['bars'] += 1; pos['lsc'] = row.time
            side=pos['side']; stop=pos['stop']; tgt=pos['target']
            sh = row.low<=stop if side==1 else row.high>=stop
            th = tgt is not None and (row.high>=tgt if side==1 else row.low<=tgt)
            ex=None; rsn=None
            ir=(profile.rollover_flat_utc_hour is not None
                and row.time.hour==profile.rollover_flat_utc_hour
                and row.time.minute==profile.rollover_flat_utc_minute)
            if q_pending:
                ex=row.open-side*(costs.spread/2+costs.slippage); rsn='qclose'
            elif ir:
                ex=row.open-side*(costs.spread/2+costs.slippage); rsn='rollover'
            if ex is None and sh:
                ex=stop-side*costs.slippage; rsn='stop_tie' if th else 'stop'
            elif ex is None and th and not pos['part']:
                qa=pos['lots']*profile.partial_fraction
                p=(tgt-pos['entry'])*side*qa*costs.contract_size-costs.commission_per_lot*qa
                cash+=p; pos['rp']+=p; pos['part']=True; pos['pb']=k
                if profile.breakeven_r is not None:
                    pos['stop']=pos['entry']+side*profile.breakeven_r*pos['risk']
                pos['ext']=row.high if side==1 else row.low
            elif ex is None and pos['part'] and profile.trail_mode!='none':
                ext=max(pos['ext'],row.high) if side==1 else min(pos['ext'],row.low)
                pos['ext']=ext
                if k-pos['pb']>=profile.trail_delay_bars:
                    if profile.trail_mode=='step':
                        prog=(ext-pos['entry'])*side
                        steps=max(0,int(prog/profile.trail_step_trigger))
                        rc=pos['entry']+side*steps*profile.trail_step_size
                        cand=min(rc,ext-costs.tick_size) if side==1 else max(rc,ext+costs.tick_size)
                    else:
                        cand=row.close-side*row.atr*profile.trail_atr_mult
                    pos['stop']=max(pos['stop'],cand) if side==1 else min(pos['stop'],cand)
            if ex is None and pos['bars']>=profile.max_hold_bars:
                ex=row.close-side*costs.slippage; rsn='time'
            if ex is None and sig==-side and profile.reverse_mode in ('exit_only','reverse'):
                ex=row.open-side*(costs.spread/2+costs.slippage); rsn='opposite'
            if ex is not None:
                qb=pos['lots']*(1-profile.partial_fraction if pos['part'] else 1)
                p=(ex-pos['entry'])*side*qb*costs.contract_size-costs.commission_per_lot*qb
                cash+=p; tot=pos['rp']+p+pos['swp']
                ledger.append({'entry_time':pos['t'],'exit_time':row.time,'side':side,
                               'pnl':tot,'tier':pos['tier'],'bars':pos['bars'],'reason':rsn})
                pos=None
                if q_pending:
                    profit=cash-base_eq
                    if profit>0:
                        cash-=profit; withdrawals.append((row.time,profit))
                    last_q_time=row.time; q_pending=False; peak=cash
        elif sig and pd.notna(row.atr):
            side=sig; t=int(tier_arr[k]); take=not(remove_tier_b and t==2)
            if take:
                if t==0: t=3
                dist=_distance(row,side,profile)
                mult={1:a_mult,3:c_mult}.get(t,0.5)
                if mult>0:
                    base = cash if compound else base_eq
                    rd=base*base_risk_pct*mult
                    lots=max(0.01, rd/(dist*costs.contract_size))
                    entry=row.open+side*(costs.spread/2+costs.slippage)
                    tgt=None if profile.target_mode=='none' else entry+side*(
                        profile.target_value if profile.target_mode=='fixed'
                        else profile.target_value*dist)
                    pos={'side':side,'entry':entry,'t':row.time,'risk':dist,
                         'stop':entry-side*dist,'target':tgt,'lots':lots,
                         'part':False,'bars':0,'swp':0.0,'rp':0.0,
                         'lsc':row.time,'pb':0,'ext':entry,'tier':t}
        eq=eq_now(cash,pos,row.close)
        if eq>peak: peak=eq
        if peak>0:
            dd=(peak-eq)/peak*100
            if dd>maxdd: maxdd=dd

    if pos is not None:
        row=rows[-1]; side=pos['side']
        ex=row.close-side*costs.slippage
        qb=pos['lots']*(1-profile.partial_fraction if pos['part'] else 1)
        p=(ex-pos['entry'])*side*qb*costs.contract_size-costs.commission_per_lot*qb
        cash+=p; tot=pos['rp']+p+pos['swp']
        ledger.append({'entry_time':pos['t'],'exit_time':row.time,'side':side,
                       'pnl':tot,'tier':pos['tier'],'bars':pos['bars'],'reason':'eod'})
    t=pd.DataFrame(ledger); months=max((rows[-1].time-rows[0].time).days/30.44,1)
    if len(t):
        w=t[t.pnl>0]; l=t[t.pnl<=0]
        twd=sum(x[1] for x in withdrawals)
        pf=float(w.pnl.sum()/abs(l.pnl.sum())) if len(l) and l.pnl.sum()<0 else None
        def tb(tn):
            s=t[t.tier==tn]
            return len(s),round(float(s.pnl.sum()),2),round(float(s.pnl.mean()),2) if len(s) else 0
        a_n,a_p,a_e=tb(1); b_n,b_p,b_e=tb(2); c_n,c_p,c_e=tb(3)
        summary=dict(
            trades=len(t),win_rate=round(len(w)/len(t)*100,1),
            profit_factor=round(pf,2) if pf else None,
            final_equity=round(cash,2),total_withdrawn=round(twd,2),
            total_profit=round((cash-initial_equity)+twd,2),
            return_pct=round(((cash-initial_equity)+twd)/initial_equity*100,1),
            max_drawdown_pct=round(maxdd,2),
            trades_per_month=round(len(t)/months,1),
            avg_pnl_per_trade=round(float(t.pnl.mean()),2),
            avg_win=round(float(w.pnl.mean()),2) if len(w) else 0,
            avg_loss=round(float(l.pnl.mean()),2) if len(l) else 0,
            n_withdrawals=len(withdrawals),
            tierA_trades=a_n,tierA_pnl=a_p,tierA_et=a_e,
            tierB_trades=b_n,tierB_pnl=b_p,tierB_et=b_e,
            tierC_trades=c_n,tierC_pnl=c_p,tierC_et=c_e,
        )
    else:
        summary=dict(trades=0,max_drawdown_pct=0)
    return t, summary, withdrawals

def P(s):
    pf=f"{s['profit_factor']:.2f}" if s['profit_factor'] else "-"
    print(f"  Trades:{s['trades']:4d}  WR:{s['win_rate']:5.1f}%  PF:{pf}  Final:${s['final_equity']:9.2f}  WD:${s['total_withdrawn']:9.2f}")
    print(f"  TOTAL: ${s['total_profit']:,.2f} ({s['return_pct']}%)  DD:{s['max_drawdown_pct']:.2f}%  TPM:{s['trades_per_month']:.1f}  E/T:${s['avg_pnl_per_trade']:.2f}")
    if 'tierA_trades' in s:
        print(f"  A:{s['tierA_trades']} tr (${s['tierA_et']:.2f} E/T)  B:BLOCKED  C:{s['tierC_trades']} tr (${s['tierC_et']:.2f} E/T)  WDs:{s['n_withdrawals']}")

def main():
    t0=time.time()
    print("Loading data...")
    m5=pd.read_csv(os.path.join(DATA,'raw','GOLD m5.txt'),sep='\t')
    m5.columns=['date','time','open','high','low','close','tv','vol','sp']
    m5['time']=pd.to_datetime(m5['date']+' '+m5['time'])
    m5=m5.sort_values('time').reset_index(drop=True)[['time','open','high','low','close']]
    print(f"  {len(m5)} bars  {m5.time.min()} → {m5.time.max()}")
    print("Building signals...")
    profile=TRIPLE_V1_2_PROFILE(); costs=TRIPLE_V1_2_COSTS()
    signals=build_triple(m5,server_utc_offset_hours=3)
    signals=_apply_rollover_signal_block(signals,profile.rollover_flat_utc_hour,profile.rollover_flat_utc_minute)
    signals=signals.copy(); signals['tier']=classify_tiers(signals,m5)
    print(f"  {int((signals['exec_signal'].values!=0).sum())} raw signals\n")
    months=(m5.time.iloc[-1]-m5.time.iloc[0]).days/30.44

    all_res=[]

    # Baseline V1.2.2 (canonical)
    print("="*120); print("BASELINE: V1.2.2 vanilla"); print("="*120)
    from core.execution_lab import run_execution_lab
    bl,_ = run_execution_lab(signals.drop(columns=['tier']),profile,costs,initial_equity=1000,risk_pct=0.016)
    w=bl[bl.pnl>0]; l=bl[bl.pnl<=0]
    eq_c=1000+bl.pnl.cumsum()
    bdd=((eq_c.cummax()-eq_c)/eq_c.cummax()).max()*100
    bp=float(bl.pnl.sum())
    print(f"  Trades:{len(bl):4d}  WR:{len(w)/len(bl)*100:5.1f}%  PF:{w.pnl.sum()/abs(l.pnl.sum()):.2f}")
    print(f"  TOTAL: ${bp:,.2f}  DD:{bdd:.2f}% (closed-trade)  TPM:{len(bl)/months:.1f}  E/T:${bl.pnl.mean():.2f}")
    all_res.append(("V1.2.2 vanilla",bp,bdd)); print()

    # M1 only
    print("="*120); print("M1: Remove Tier B, fixed 0.01-equivalent"); print("="*120)
    _,s1,_=simulate(signals,costs,profile,a_mult=1.0,c_mult=1.0,compound=False,quarterly_withdraw=False)
    P(s1); all_res.append(("M1: remove Tier B",s1['total_profit'],s1['max_drawdown_pct'])); print()

    # M1+M2: fixed (no compound), tiered sizing
    print("="*120); print("M1+M2: Remove Tier B + tiered sizing, no compound, DD≤20%"); print("="*120)
    t1=time.time(); best=None
    for a in np.arange(0.5,4.01,0.25):
        for c in np.arange(0.0,1.51,0.25):
            _,s,_=simulate(signals,costs,profile,a_mult=a,c_mult=c,compound=False,quarterly_withdraw=False)
            if s['max_drawdown_pct']<=20 and (best is None or s['total_profit']>best['total_profit']):
                best=s;bp=(a,c)
    print(f"  ({time.time()-t1:.0f}s) Best A={bp[0]:.2f}x C={bp[1]:.2f}x")
    _,s2,_=simulate(signals,costs,profile,a_mult=bp[0],c_mult=bp[1],compound=False,quarterly_withdraw=False)
    P(s2); all_res.append((f"M1+M2 (A={bp[0]:.2f},C={bp[1]:.2f})",s2['total_profit'],s2['max_drawdown_pct'])); print()

    # M1+M2+M3 no-WD compound
    print("="*120); print("M1+M2+M3: Tiered + COMPOUND, NO quarterly withdrawals, DD≤20%"); print("="*120)
    t1=time.time(); best=None
    for a in np.arange(0.4,1.61,0.1):
        for c in np.arange(0.0,0.81,0.1):
            _,s,_=simulate(signals,costs,profile,a_mult=a,c_mult=c,compound=True,quarterly_withdraw=False)
            if s['max_drawdown_pct']<=20 and (best is None or s['total_profit']>best['total_profit']):
                best=s;bp=(a,c)
    print(f"  ({time.time()-t1:.0f}s) Best A={bp[0]:.2f}x C={bp[1]:.2f}x")
    _,s3,_=simulate(signals,costs,profile,a_mult=bp[0],c_mult=bp[1],compound=True,quarterly_withdraw=False)
    P(s3); all_res.append((f"M1+M2+M3 no-WD (A={bp[0]:.2f},C={bp[1]:.2f})",s3['total_profit'],s3['max_drawdown_pct'])); print()

    # FULL STACK with quarterly withdrawals
    print("="*120); print("FULL STACK M1+M2+M3: Tiered + compound + QUARTERLY WITHDRAWALS, DD≤20%"); print("="*120)
    t1=time.time(); best=None
    for a in np.arange(0.4,2.01,0.1):
        for c in np.arange(0.0,1.01,0.1):
            _,s,_=simulate(signals,costs,profile,a_mult=a,c_mult=c,compound=True,quarterly_withdraw=True)
            if s['max_drawdown_pct']<=20 and (best is None or s['total_profit']>best['total_profit']):
                best=s;bp=(a,c)
    if best is None:
        print("  ** No combos passed DD≤20% — searching DD≤25% **")
        for a in np.arange(0.3,1.51,0.1):
            for c in np.arange(0.0,0.81,0.1):
                _,s,_=simulate(signals,costs,profile,a_mult=a,c_mult=c,compound=True,quarterly_withdraw=True)
                if s['max_drawdown_pct']<=25 and (best is None or s['total_profit']>best['total_profit']):
                    best=s;bp=(a,c)
    print(f"  ({time.time()-t1:.0f}s) Best A={bp[0]:.2f}x C={bp[1]:.2f}x")
    ledg,s4,wd=simulate(signals,costs,profile,a_mult=bp[0],c_mult=bp[1],compound=True,quarterly_withdraw=True)
    P(s4); all_res.append((f"FULL (A={bp[0]:.2f},C={bp[1]:.2f})",s4['total_profit'],s4['max_drawdown_pct']))
    print(f"  Withdrawals:")
    for i,(wt,wa) in enumerate(wd,1):
        print(f"    Q{i} {str(wt)[:19]}  ${wa:,.2f}")
    print()

    # Final table
    print("="*120); print("FINAL COMPARISON (MTM DD, mark-to-market accurate)"); print("="*120)
    print(f"{'#':>2} {'CONFIG':60s} {'PROFIT$':>10s} {'DD%':>7s} {'vs base':>9s}")
    print("-"*95)
    for i,(n,p,d) in enumerate(all_res,1):
        delta=(p/all_res[0][1]-1)*100 if i>1 else 0
        print(f"{i:2d} {n:60s} ${p:9,.0f} {d:6.2f}%  {delta:+.1f}%" if i>1 else
              f"{i:2d} {n:60s} ${p:9,.0f} {d:6.2f}%  (anchor)")

    out=os.path.join(BASE,'v123_final_results.json')
    with open(out,'w') as f: json.dump([{'name':n,'profit':p,'dd':d} for n,p,d in all_res],f,indent=2)
    print(f"\nTotal time: {time.time()-t0:.0f}s → {out}")

if __name__=='__main__':
    main()
