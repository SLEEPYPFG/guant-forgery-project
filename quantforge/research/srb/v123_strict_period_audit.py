"""
Audit v2: uses the VERIFIED simulator (v123_quarterly_7525_test.py, which gave
correct chain-of-custody numbers and showed 17-19% DD).
Outputs results in strict 30-day periods and 90-day quarters (day count from
first bar, not calendar months), so there is zero calendar/month ambiguity.
"""
import os, sys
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
INITIAL=1000.0; BASE_RISK=0.016; QDAYS=90; PDAYS=30; CB=800.0

def eq_now(c,p,close,costs,pf):
    if p is None: return c
    q=p['lots']*(1-pf if p['part'] else 1)
    return c+(close-p['entry'])*p['side']*q*costs.contract_size

# Verified simulator (same logic as v123_quarterly_7525_test.py which showed correct math)
def sim(signals_df,costs,profile,tier_mult=None,remove_tier_b=True):
    cash=float(INITIAL); pos=None; ledger=[]; twd=0.0
    rows=list(signals_df.itertuples())
    ta=signals_df['tier'].values.astype(np.int8) if 'tier' in signals_df.columns else np.ones(len(rows),dtype=np.int8)
    qst=rows[0].time; qsb=cash; qp=cash; qmdd=0.0; pf=profile.partial_fraction
    # daily equity for re-binning
    eq_curve=[]
    for k,row in enumerate(rows):
        dq=(row.time-qst).total_seconds()/86400
        if dq>=QDAYS:
            if pos is not None:
                s=pos['side']; ex=row.open-s*(costs.spread/2+costs.slippage)
                q=pos['lots']*(1-pf if pos['part'] else 1)
                p=(ex-pos['entry'])*s*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos['rp']+p+pos['swp']
                ledger.append({'time':row.time,'type':'Q_CLOSE','pnl':tot,'cash':cash})
                pos=None
            qp_=cash-qsb
            if qp_>0: w=0.75*qp_; r=0.25*qp_; cash=qsb+r; twd+=w
            else: w=0.0; r=0.0
            ledger.append({'time':row.time,'type':'WD','pnl':-w,'cash':cash,'q_profit':qp_})
            qsb=cash; qst=row.time; qp=cash; qmdd=0.0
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
            if ir: ex=row.open-side*(costs.spread/2+costs.slippage); rsn='ROLL'
            if ex is None and sh: ex=stop-side*costs.slippage; rsn='STOP'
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
                ex=row.close-side*costs.slippage; rsn='TIME'
            if ex is None and s==-side and profile.reverse_mode in ('exit_only','reverse'):
                ex=row.open-side*(costs.spread/2+costs.slippage); rsn='OPP'
            if ex is not None:
                q=pos['lots']*(1-pf if pos['part'] else 1)
                p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos['rp']+p+pos['swp']
                ledger.append({'time':row.time,'type':'TRADE','pnl':tot,'cash':cash,'reason':rsn})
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
                    pos={'side':side,'entry':entry,'t':row.time,'risk':dist,'stop':entry-side*dist,
                         'target':tgt,'lots':lots,'part':False,'bars':0,'swp':0.0,'rp':0.0,
                         'lsc':row.time,'pb':0,'ext':entry,'tier':t}
        eq=eq_now(cash,pos,row.close,costs,pf)
        qp=max(qp,eq)
        if qp>0: qmdd=max(qmdd,(qp-eq)/qp*100)
        days_since_start=(row.time-rows[0].time).total_seconds()/86400
        eq_curve.append({'time':row.time,'days':days_since_start,'cash':cash,'mtm':eq,
                         'p':int(days_since_start/PDAYS),'q':int(days_since_start/QDAYS)})
    if pos is not None:
        row=rows[-1]; side=pos['side']
        ex=row.close-side*costs.slippage
        q=pos['lots']*(1-pf if pos['part'] else 1)
        p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
        cash+=p; tot=pos['rp']+p+pos['swp']
        ledger.append({'time':row.time,'type':'TRADE','pnl':tot,'cash':cash,'reason':'FINAL'})
    return pd.DataFrame(ledger), pd.DataFrame(eq_curve), twd, cash

def report(name, ev, eq, init_twd, final_cash):
    total_days=eq['days'].iloc[-1]
    n_p=int(total_days/PDAYS)+1
    n_q=int(total_days/QDAYS)+1
    t0=eq['time'].iloc[0]
    print(f"\n{'='*140}")
    print(f"# {name}")
    print(f"# Day 0 = {t0}, last bar day = {total_days:.1f}")
    print(f"{'='*140}")

    # 30-day periods
    print(f"\n── 30-DAY PERIODS (each row = exactly 30 days of trading) ──\n")
    print(f"{'P':>2} {'Day range':>9} {'Start mtm':>10} {'End cash':>10} {'Trades P&L':>11} {'#Tr':>4} {'Peak mtm':>10} {'Trough mtm':>11} {'DD from start':>14} {'Intra-pk DD':>11}  Notes")
    print("-"*150)
    p_data=[]
    for pi in range(n_p):
        ds=pi*PDAYS; de=(pi+1)*PDAYS
        sub=eq[(eq['days']>=ds)&(eq['days']<de)]
        if len(sub)==0: continue
        start_mtm=sub.iloc[0]['mtm']
        end_cash=sub.iloc[-1]['cash']
        peak=sub['mtm'].max(); trough=sub['mtm'].min()
        # DD from period start to trough
        dd_start_trough=(start_mtm-trough)/start_mtm*100 if (start_mtm>0 and trough<start_mtm) else 0
        intra_pk_dd=(peak-trough)/peak*100 if peak>0 else 0
        # Trades closed in this period
        tr=ev[(ev['type']=='TRADE')]
        # assign trade to period by time
        tr=tr.copy()
        tr['days']=(pd.to_datetime(tr['time'])-t0).dt.total_seconds()/86400
        tr_in=tr[(tr['days']>=ds)&(tr['days']<de)]
        n_tr=len(tr_in); tr_pnl=tr_in['pnl'].sum() if n_tr else 0
        # WDs in this period
        wds=ev[ev['type']=='WD']
        if len(wds):
            wds=wds.copy()
            wds['days']=(pd.to_datetime(wds['time'])-t0).dt.total_seconds()/86400
            wd_in=wds[(wds['days']>=ds)&(wds['days']<de)]
            wd_amt=-wd_in['pnl'].sum() if len(wd_in) else 0
        else:
            wd_amt=0
        note=""
        if wd_amt>0:
            note=f"← quarter ends here, WD ${wd_amt:,.2f} to bank"
        if de>total_days:
            note+=" (partial)"
        print(f"{pi+1:2d} {ds:3.0f}-{min(de,total_days):<3.0f}  ${start_mtm:9.2f} ${end_cash:9.2f} ${tr_pnl:+10.2f} {n_tr:4d} ${peak:9.2f} ${trough:10.2f} {dd_start_trough:13.2f}% {intra_pk_dd:10.2f}%  {note}")
        p_data.append({'pi':pi+1,'start':start_mtm,'end':end_cash,'pnl':tr_pnl,
                       'n':n_tr,'peak':peak,'trough':trough,'dd_start':dd_start_trough,
                       'dd_intra':intra_pk_dd,'wd':wd_amt})

    # 90-day quarters
    print(f"\n── 90-DAY QUARTERS (each = 3 × 30-day periods) ──\n")
    print(f"{'Q':>2} {'Day range':>9} {'Start $':>10} {'End pre-WD':>11} {'Profit $':>10} {'WD 75%':>10} {'Retain':>10} {'Next Q $':>10} {'DD from start':>14} {'Worst intra-Q':>13} {'#Tr':>5}")
    print("-"*140)
    q_data=[]; q_next=INITIAL
    for qi in range(n_q):
        ds=qi*QDAYS; de=(qi+1)*QDAYS
        sub=eq[(eq['days']>=ds)&(eq['days']<de)]
        if len(sub)==0: continue
        # find WD event
        wds=ev[ev['type']=='WD']
        wd_in=None
        if len(wds):
            wds=wds.copy()
            wds['days']=(pd.to_datetime(wds['time'])-t0).dt.total_seconds()/86400
            wd_in=wds[(wds['days']>=ds)&(wds['days']<de)]
        if wd_in is not None and len(wd_in):
            wd_row=wd_in.iloc[-1]
            wd_amt=-wd_row['pnl']
            end_pre=wd_row['cash']+wd_amt
            ret=end_pre-q_next-wd_amt
            next_start=q_next+ret
            is_last=False
        else:
            end_pre=sub.iloc[-1]['cash']
            wd_amt=0; ret=0; next_start=end_pre; is_last=True
        profit=end_pre-q_next
        peak=sub['mtm'].max(); trough=sub['mtm'].min()
        dd_start=(q_next-trough)/q_next*100 if trough<q_next else 0
        intra=(peak-trough)/peak*100 if peak>0 else 0
        tr=ev[ev['type']=='TRADE']
        tr=tr.copy()
        tr['days']=(pd.to_datetime(tr['time'])-t0).dt.total_seconds()/86400
        tr_in=tr[(tr['days']>=ds)&(tr['days']<de)]
        n_tr=len(tr_in)
        tag=" (PARTIAL, no WD)" if is_last and de>total_days else (" (final, no WD)" if is_last else "")
        print(f"{qi+1:2d} {ds:3.0f}-{min(de,total_days):<3.0f}  ${q_next:9.2f} ${end_pre:10.2f} ${profit:+9.2f} ${wd_amt:9.2f} ${ret:9.2f} ${next_start:9.2f} {dd_start:13.2f}% {intra:12.2f}% {n_tr:5d}{tag}")
        q_data.append({'qi':qi+1,'start':q_next,'end_pre':end_pre,'profit':profit,
                       'wd':wd_amt,'ret':ret,'next':next_start,'dd_start':dd_start,
                       'dd_intra':intra,'trades':n_tr})
        q_next=next_start

    print(f"\n── TOTALS ──\n")
    tp=sum(q['profit'] for q in q_data); tw=sum(q['wd'] for q in q_data); fn=q_data[-1]['next']
    print(f"  Start:                   ${INITIAL:,.2f}")
    print(f"  Total profit (sum of Q): ${tp:,.2f}")
    print(f"  Withdrawn to bank (75%): ${tw:,.2f}")
    print(f"  Final account balance:   ${fn:,.2f}")
    print(f"  Cash in hand (WD+final): ${tw+fn:,.2f}")
    print(f"  Return on $1k:           {(tw+fn-INITIAL)/INITIAL*100:.1f}%")
    worst_start_dd=max(q['dd_start'] for q in q_data)
    worst_intra=max(q['dd_intra'] for q in q_data)
    print(f"  Worst DD from Q-start:   {worst_start_dd:.2f}%  (how far below entry you went)")
    print(f"  Worst intra-Q peak DD:   {worst_intra:.2f}%  (peak-to-trough within quarter, open trades)")
    print(f"  Total trades:            {sum(q['trades'] for q in q_data)}")
    print(f"  Profitable quarters:     {sum(1 for q in q_data if q['profit']>0)}/{len(q_data)}")
    return p_data,q_data

def main():
    print("Loading data & building signals...")
    m5=pd.read_csv(os.path.join(DATA,'raw','GOLD m5.txt'),sep='\t')
    m5.columns=['date','time','open','high','low','close','tv','vol','sp']
    m5['time']=pd.to_datetime(m5['date']+' '+m5['time'])
    m5=m5.sort_values('time').reset_index(drop=True)[['time','open','high','low','close']]
    print(f"  {len(m5)} bars  {m5.time.min()} → {m5.time.max()}")
    profile=TRIPLE_V1_2_PROFILE(); costs=TRIPLE_V1_2_COSTS()
    signals=build_triple(m5,server_utc_offset_hours=3)
    signals=_apply_rollover_signal_block(signals,profile.rollover_flat_utc_hour,profile.rollover_flat_utc_minute)
    signals=signals.copy(); signals['tier']=classify_tiers(signals,m5)

    all_q={}
    for name,tm,rtb in [
        ("V1.2.2 VANILLA (1.6% risk, no filters)", None, False),
        ("V1.2.3 FULL STACK (A=2.0x=3.2%, B blocked, C=1.0x=1.6%)", {1:2.0,3:1.0}, True),
    ]:
        ev,eq,twd,fc=sim(signals,costs,profile,tier_mult=tm,remove_tier_b=rtb)
        p_data,q_data=report(name,ev,eq,twd,fc)
        all_q[name]={'p':p_data,'q':q_data}

    # Head-to-head
    n1=list(all_q.keys())[0]; n2=list(all_q.keys())[1]
    q1=all_q[n1]['q']; q2=all_q[n2]['q']
    print(f"\n\n{'='*140}")
    print(f"# HEAD-TO-HEAD (30/90-day strict windows)")
    print(f"{'='*140}\n")
    print(f"{'Q':>2} {'Days':>9}  {n1+'] Profit':>16} {'DD from start':>14}  {n2+'] Profit':>16} {'DD from start':>14}  {'Diff $':>12}")
    print("-"*120)
    for a,b in zip(q1,q2):
        d=b['profit']-a['profit']
        print(f"{a['qi']:2d} {a['qi']*90-90:3.0f}-{min(a['qi']*90,518):<3.0f}   ${a['profit']:+14,.2f} {a['dd_start']:13.2f}%   ${b['profit']:+14,.2f} {b['dd_start']:13.2f}%   ${d:+11,.2f}")
    t1p=sum(q['profit'] for q in q1); t2p=sum(q['profit'] for q in q2)
    t1w=sum(q['wd'] for q in q1); t2w=sum(q['wd'] for q in q2)
    f1=q1[-1]['next']; f2=q2[-1]['next']
    print("-"*120)
    print(f"     Total profit:   ${t1p:>+14,.2f}                   ${t2p:>+14,.2f}                   ${t2p-t1p:>+11,.2f}")
    print(f"     Withdrawn:      ${t1w:>+14,.2f}                   ${t2w:>+14,.2f}")
    print(f"     Final balance:  ${f1:>+14,.2f}                   ${f2:>+14,.2f}")
    print(f"     Cash in hand:   ${t1w+f1:>+14,.2f}                   ${t2w+f2:>+14,.2f}                   ${(t2w+f2)-(t1w+f1):>+11,.2f}")

if __name__=='__main__':
    main()
