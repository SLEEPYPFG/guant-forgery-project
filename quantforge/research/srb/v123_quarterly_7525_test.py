"""
V1.2.2 vs V1.2.3 — Quarterly 75/25 Profit Retention Test (cleaned-up v2)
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
INITIAL=1000.0
CB=0.80*INITIAL
BASE_RISK=0.016
QDAYS=90

def eq_now(c,p,close,costs,partial_frac):
    if p is None: return c
    qty=p['lots']*(1-partial_frac if p['part'] else 1)
    return c+(close-p['entry'])*p['side']*qty*costs.contract_size

def run(signals_df,costs,profile,tier_mult=None,remove_tier_b=True):
    cash=float(INITIAL); pos=None; ledger=[]; qlog=[]; twd=0.0
    rows=list(signals_df.itertuples())
    ta=signals_df['tier'].values.astype(np.int8) if 'tier' in signals_df.columns else np.ones(len(rows),dtype=np.int8)
    qst=rows[0].time; qsb=cash; qp=cash; qmdd=0.0; stopped=False; pf=profile.partial_fraction

    def close_q(c,p,row):
        nonlocal twd
        if p is not None:
            s=p['side']; ex=row.open-s*(costs.spread/2+costs.slippage)
            q=p['lots']*(1-pf if p['part'] else 1)
            pn=(ex-p['entry'])*s*q*costs.contract_size-costs.commission_per_lot*q
            c+=pn; tot=p['rp']+pn+p['swp']
            ledger.append({'entry_time':p['t'],'exit_time':row.time,'side':s,
                           'pnl':tot,'tier':p['t'],'bars':p['bars'],'reason':'quarter'})
            p=None
        qp_=c-qsb
        if qp_>0:
            w=0.75*qp_; r=0.25*qp_; c=qsb+r; twd+=w
        else:
            w=0.0; r=0.0
        ns=c; cb=ns<CB
        qlog.append({'q':len(qlog)+1,'end':row.time,'start':qsb,'end_pre_wd':c+w if qp_>0 else c,
                     'profit':qp_,'wd':w,'ret':r,'new_start':ns,'qdd':qmdd,'cb':cb,'partial':False})
        return c,p,ns,row.time,cb

    for k,row in enumerate(rows):
        if stopped: break
        dq=(row.time-qst).total_seconds()/86400
        if dq>=QDAYS:
            cash,pos,qsb,qst,cb=close_q(cash,pos,row)
            qp=qsb; qmdd=0.0
            if cb: stopped=True; continue

        s=int(getattr(row,'exec_signal',0))
        if pos is not None:
            sw,se,st=_swap_between(pos['lsc'],row.time,pos['side'],pos['lots'],costs)
            if sw: cash+=sw; pos['swp']+=sw
            pos['bars']+=1; pos['lsc']=row.time
            side=pos['side']; stop=pos['stop']; tgt=pos['target']
            sh=row.low<=stop if side==1 else row.high>=stop
            th=tgt is not None and (row.high>=tgt if side==1 else row.low<=tgt)
            ex=None; rsn=None
            ir=(profile.rollover_flat_utc_hour is not None and
                row.time.hour==profile.rollover_flat_utc_hour and
                row.time.minute==profile.rollover_flat_utc_minute)
            if ir: ex=row.open-side*(costs.spread/2+costs.slippage); rsn='roll'
            if ex is None and sh:
                ex=stop-side*costs.slippage; rsn='stop_tie' if th else 'stop'
            elif ex is None and th and not pos['part']:
                qa=pos['lots']*pf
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
            if ex is None and s==-side and profile.reverse_mode in ('exit_only','reverse'):
                ex=row.open-side*(costs.spread/2+costs.slippage); rsn='opp'
            if ex is not None:
                q=pos['lots']*(1-pf if pos['part'] else 1)
                p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos['rp']+p+pos['swp']
                ledger.append({'entry_time':pos['t'],'exit_time':row.time,'side':side,
                               'pnl':tot,'tier':pos['t'],'bars':pos['bars'],'reason':rsn})
                pos=None
        elif s and pd.notna(row.atr):
            side=s; t=int(ta[k]); take=not(remove_tier_b and t==2)
            if take:
                if t==0: t=3
                dist=_distance(row,side,profile)
                mult=1.0 if tier_mult is None else tier_mult.get(t,1.0)
                if mult>0:
                    rd=cash*BASE_RISK*mult
                    lots=max(0.01,rd/(dist*costs.contract_size))
                    entry=row.open+side*(costs.spread/2+costs.slippage)
                    tgt=None if profile.target_mode=='none' else entry+side*(
                        profile.target_value if profile.target_mode=='fixed'
                        else profile.target_value*dist)
                    pos={'side':side,'entry':entry,'t':row.time,'risk':dist,
                         'stop':entry-side*dist,'target':tgt,'lots':lots,'part':False,
                         'bars':0,'swp':0.0,'rp':0.0,'lsc':row.time,'pb':0,
                         'ext':entry,'tier':t}
        eq=eq_now(cash,pos,row.close,costs,pf)
        qp=max(qp,eq)
        if qp>0: qmdd=max(qmdd,(qp-eq)/qp*100)

    if pos is not None:
        row=rows[-1]; side=pos['side']
        ex=row.close-side*costs.slippage
        q=pos['lots']*(1-pf if pos['part'] else 1)
        p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
        cash+=p; tot=pos['rp']+p+pos['swp']
        ledger.append({'entry_time':pos['t'],'exit_time':row.time,'side':side,
                       'pnl':tot,'tier':pos['tier'],'bars':pos['bars'],'reason':'eod'})
        eq=cash
    # Final partial quarter (no WD)
    fp=cash-qsb
    qlog.append({'q':len(qlog)+1,'end':rows[-1].time,'start':qsb,'end_pre_wd':cash,
                 'profit':fp,'wd':0,'ret':0,'new_start':cash,'qdd':qmdd,'cb':False,'partial':True})

    t=pd.DataFrame(ledger)
    months=(rows[-1].time-rows[0].time).days/30.44
    if len(t):
        w=t[t.pnl>0]; l=t[t.pnl<=0]
        pf_=float(w.pnl.sum()/abs(l.pnl.sum())) if len(l) and l.pnl.sum()<0 else None
        tp=twd+(cash-INITIAL)
        sum_=dict(trades=len(t),wr=round(len(w)/len(t)*100,1),
                  pf=round(pf_,2) if pf_ else None,final=round(cash,2),
                  wd=round(twd,2),profit=round(tp,2),ret=round(tp/INITIAL*100,1),
                  bank=round(twd+cash,2),tpm=round(len(t)/months,1),
                  et=round(float(t.pnl.mean()),2),
                  aw=round(float(w.pnl.mean()),2) if len(w) else 0,
                  al=round(float(l.pnl.mean()),2) if len(l) else 0,
                  nq=len(qlog),worst_qdd=round(max(q['qdd'] for q in qlog),2),
                  stopped=stopped)
    else:
        sum_=dict(trades=0,profit=0,stopped=stopped)
    return t,qlog,sum_

def ps(s,name):
    pf=f"{s['pf']:.2f}" if s.get('pf') else "-"
    print(f"\n{'='*120}")
    print(f"{name}")
    print(f"{'='*120}")
    print(f"  Trades:{s['trades']:4d}  WR:{s['wr']:5.1f}%  PF:{pf}")
    print(f"  Final account:    ${s['final']:>10,.2f}")
    print(f"  Total withdrawn:  ${s['wd']:>10,.2f}")
    print(f"  TOTAL PROFIT:     ${s['profit']:>10,.2f}  ({s['ret']:.1f}% on $1k)")
    print(f"  CASH IN HAND:     ${s['bank']:>10,.2f}  (withdrawn + account)")
    print(f"  Worst quarter DD: {s['worst_qdd']:.2f}%")
    print(f"  Trades/month: {s['tpm']:.1f}  E/T: ${s['et']:.2f}  AvgW:${s['aw']:.2f} AvgL:${s['al']:.2f}")
    if s['stopped']: print(f"  *** CIRCUIT BREAKER HIT ***")

def pq(qlog):
    print(f"\n  {'Q':>2} {'End date':19s} {'Start$':>9} {'End$':>9} {'Profit$':>9} {'WD 75%$':>9} {'Retain$':>9} {'Next$':>9} {'QDD%':>6} {'Stop':>5}")
    print("  "+"-"*105)
    for q in qlog:
        tag=" (P)" if q['partial'] else ""
        st="STOP" if q['cb'] else ""
        print(f"  {q['q']:2d} {str(q['end'])[:19]:19s} ${q['start']:8.2f} ${q['end_pre_wd']:8.2f} "
              f"${q['profit']:8.2f} ${q['wd']:8.2f} ${q['ret']:8.2f} ${q['new_start']:8.2f} "
              f"{q['qdd']:5.2f}% {st:>5}{tag}")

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

    # V1.2.2 vanilla
    lv2,lq2,ls2=run(signals,costs,profile,tier_mult=None,remove_tier_b=False)
    ps(ls2,"V1.2.2 VANILLA — Quarterly 75/25 (1.6% per trade, no filters, no tier sizing)")
    pq(lq2)

    # V1.2.3 FULL STACK
    lv3,lq3,ls3=run(signals,costs,profile,tier_mult={1:2.0,3:1.0},remove_tier_b=True)
    ps(ls3,"V1.2.3 FULL STACK — Quarterly 75/25 (A=2.0x=3.2%, B=BLOCKED, C=1.0x=1.6%)")
    pq(lq3)

    # Comparison
    print(f"\n{'='*120}")
    print("COMPARISON")
    print(f"{'='*120}")
    print(f"{'Metric':35s} {'V1.2.2 vanilla':>18s} {'V1.2.3 FULL':>18s} {'Advantage':>15s}")
    print("-"*90)
    rows=[('trades','Total trades','d'),
          ('wr','Win rate %','.1f'),
          ('pf','Profit factor','.2f'),
          ('final','Final account $',',.0f'),
          ('wd','Total withdrawn $',',.0f'),
          ('profit','TOTAL PROFIT $',',.0f'),
          ('ret','Return %','.0f'),
          ('bank','Cash in hand $',',.0f'),
          ('worst_qdd','Worst quarter DD%','.1f'),
          ('tpm','Trades/month','.1f'),
          ('et','Avg PnL/trade $','.2f'),
          ('nq','Quarters traded','d')]
    for k,lbl,fmt in rows:
        v2=ls2.get(k,0); v3=ls3.get(k,0)
        adv=(v3/v2-1)*100 if isinstance(v2,(int,float)) and v2!=0 else 0
        f='{:'+fmt+'}'
        print(f"  {lbl:33s} {f.format(v2):>18} {f.format(v3):>18} {adv:>+14.1f}%")
    print(f"  {'Circuit breaker hit':33s} {'YES' if ls2['stopped'] else 'no':>18} {'YES' if ls3['stopped'] else 'no':>18}")

    out=os.path.join(BASE,'v123_quarterly_7525_results.json')
    with open(out,'w') as f:
        json.dump({'v122':ls2,'v123':ls3,'v122_q':lq2,'v123_q':lq3},f,indent=2,default=str)
    print(f"\nSaved → {out}  ({time.time()-t0:.0f}s)")

if __name__=='__main__':
    main()
