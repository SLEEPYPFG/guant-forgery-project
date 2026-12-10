"""
Period-based audit: 30-day periods and 90-day quarters (not calendar months).
Quarter N = days [90*(N-1), 90*N) from first bar.
At the start of bar that crosses a 90-day boundary: force-close open
position (at that bar open), apply 75% WD / 25% retain, reset cash.
This is identical to the prior simulation but reported in 30/90-day
windows instead of calendar months so there's zero ambiguity.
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
INITIAL=1000.0; BASE_RISK=0.016; PERIOD=30; QUARTER=90

def simulate(name, signals_df, costs, profile, tier_mult=None, remove_tier_b=True):
    cash=float(INITIAL); pos=None
    # event log
    events=[]
    # end-of-bar mark-to-market equity curve: (bar_idx, days_from_start, cash, mtm, period, quarter)
    eq_rows=[]
    rows=list(signals_df.itertuples())
    ta=signals_df['tier'].values.astype(np.int8) if 'tier' in signals_df.columns else np.ones(len(rows),dtype=np.int8)
    pf=profile.partial_fraction
    t0=rows[0].time
    last_q_idx=-1
    q_start_cash=INITIAL

    for k,row in enumerate(rows):
        bt=row.time
        days=(bt-t0).total_seconds()/86400
        p_idx=int(days/PERIOD)
        q_idx=int(days/QUARTER)

        # --- Quarter boundary: force-close + WD if this bar starts a new quarter ---
        if q_idx>last_q_idx and last_q_idx>=0:
            # Force close open position at this bar's open
            if pos is not None:
                s=pos['side']
                ex=row.open-s*(costs.spread/2+costs.slippage)
                qty=pos['lots']*(1-pf if pos.get('part') else 1)
                p=(ex-pos['entry'])*s*qty*costs.contract_size-costs.commission_per_lot*qty
                cash+=p
                tot=pos.get('rp',0)+p+pos.get('swp',0)
                events.append({'time':bt,'type':'Q_CLOSE','pnl':tot,'cash':cash,'q':q_idx,'p':p_idx})
                pos=None
            # Apply WD on previous quarter's profit
            q_profit=cash-q_start_cash
            if q_profit>0:
                wd=0.75*q_profit; ret=0.25*q_profit
                cash=q_start_cash+ret
                events.append({'time':bt,'type':'WD','pnl':-wd,'cash':cash,'q':q_idx,'p':p_idx,
                               'q_profit':q_profit,'wd':wd,'retain':ret})
            q_start_cash=cash
        if last_q_idx<0:
            q_start_cash=INITIAL
        last_q_idx=q_idx

        sig=int(getattr(row,'exec_signal',0))

        # --- Manage existing position ---
        if pos is not None:
            sw,se,st=_swap_between(pos['lsc'],bt,pos['side'],pos['lots'],costs)
            if sw:
                cash+=sw; pos['swp']+=sw
                events.append({'time':bt,'type':'SWAP','pnl':sw,'cash':cash,'q':q_idx,'p':p_idx})
            pos['bars']+=1; pos['lsc']=bt
            side=pos['side']; stop=pos['stop']; tgt=pos['target']
            sh=row.low<=stop if side==1 else row.high>=stop
            th=tgt is not None and (row.high>=tgt if side==1 else row.low<=tgt)
            ex=None; rsn=None
            ir=(profile.rollover_flat_utc_hour is not None and
                bt.hour==profile.rollover_flat_utc_hour and
                bt.minute==profile.rollover_flat_utc_minute)
            if ir: ex=row.open-side*(costs.spread/2+costs.slippage); rsn='ROLL'
            if ex is None and sh: ex=stop-side*costs.slippage; rsn='STOP'
            elif ex is None and th and not pos.get('part',False):
                qa=pos['lots']*pf
                p=(tgt-pos['entry'])*side*qa*costs.contract_size-costs.commission_per_lot*qa
                cash+=p; pos['rp']+=p; pos['part']=True; pos['pb']=k
                if profile.breakeven_r is not None:
                    pos['stop']=pos['entry']+side*profile.breakeven_r*pos['risk']
                pos['ext']=row.high if side==1 else row.low
                events.append({'time':bt,'type':'PARTIAL','pnl':p,'cash':cash,'q':q_idx,'p':p_idx})
            elif ex is None and pos.get('part',False) and profile.trail_mode!='none':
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
            if ex is None and sig==-side and profile.reverse_mode in ('exit_only','reverse'):
                ex=row.open-side*(costs.spread/2+costs.slippage); rsn='OPP'
            if ex is not None:
                qty=pos['lots']*(1-pf if pos.get('part') else 1)
                p=(ex-pos['entry'])*side*qty*costs.contract_size-costs.commission_per_lot*qty
                cash+=p; tot=pos.get('rp',0)+p+pos.get('swp',0)
                events.append({'time':bt,'type':'TRADE','pnl':tot,'cash':cash,'q':q_idx,'p':p_idx,
                               'reason':rsn,'side':side,'tier':pos.get('tier',0)})
                pos=None

        # --- Open new position if signal ---
        elif sig and pd.notna(row.atr):
            side=sig; t=int(ta[k]); take=not(remove_tier_b and t==2)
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
                    pos={'side':side,'entry':entry,'t':bt,'risk':dist,
                         'stop':entry-side*dist,'target':tgt,'lots':lots,'part':False,
                         'bars':0,'swp':0.0,'rp':0.0,'lsc':bt,'pb':0,'ext':entry,'tier':t}

        # --- Mark-to-market equity at bar close ---
        if pos is not None:
            qty=pos['lots']*(1-pf if pos.get('part') else 1)
            mtm=cash+(row.close-pos['entry'])*pos['side']*qty*costs.contract_size
        else:
            mtm=cash
        eq_rows.append({'time':bt,'days':days,'p':p_idx,'q':q_idx,'cash':cash,'mtm':mtm})

    # Close final open position at last bar close
    if pos is not None:
        row=rows[-1]; side=pos['side']
        ex=row.close-side*costs.slippage
        qty=pos['lots']*(1-pf if pos.get('part') else 1)
        p=(ex-pos['entry'])*side*qty*costs.contract_size-costs.commission_per_lot*qty
        cash+=p; tot=pos.get('rp',0)+p+pos.get('swp',0)
        events.append({'time':row.time,'type':'TRADE','pnl':tot,'cash':cash,
                       'q':int((row.time-t0).total_seconds()/86400/QUARTER),
                       'p':int((row.time-t0).total_seconds()/86400/PERIOD),
                       'reason':'FINAL','side':side,'tier':pos.get('tier',0)})
        # update last eq row
        eq_rows[-1]['cash']=cash
        eq_rows[-1]['mtm']=cash

    ev=pd.DataFrame(events) if events else pd.DataFrame(columns=['time','type','pnl','cash','q','p'])
    eq=pd.DataFrame(eq_rows)
    return ev, eq


def report(name, ev, eq):
    total_days=eq['days'].iloc[-1]
    n_p=int(total_days/PERIOD)+1
    n_q=int(total_days/QUARTER)+1
    t0=eq['time'].iloc[0]

    print(f"\n{'='*140}")
    print(f"# {name}")
    print(f"# Data: {t0} → {eq['time'].iloc[-1]}  ({total_days:.1f} days)")
    print(f"{'='*140}")

    # 30-day periods
    print(f"\n── 30-DAY PERIODS ──\n")
    print(f"{'P':>2} {'Days':>9} {'Start$':>10} {'End$':>10} {'TrdPnL$':>10} {'#Tr':>4} {'Peak$':>10} {'Trough$':>10} {'DD%':>6}  Notes")
    print("-"*130)
    p_data=[]
    for pi in range(n_p):
        ds=pi*PERIOD; de=(pi+1)*PERIOD
        sub=eq[(eq['days']>=ds)&(eq['days']<de)]
        if len(sub)==0: continue
        start_mtm=sub.iloc[0]['mtm']
        end_cash=sub.iloc[-1]['cash']
        peak=sub['mtm'].max(); trough=sub['mtm'].min()
        dd=(peak-trough)/peak*100 if peak>0 else 0
        tr=ev[(ev['type']=='TRADE')&(ev['p']==pi)]
        n_tr=len(tr); tr_pnl=tr['pnl'].sum() if n_tr else 0
        wds=ev[(ev['type']=='WD')&(ev['p']==pi)]
        wd_amt=-wds['pnl'].sum() if len(wds) else 0
        note=""
        if wd_amt>0:
            q_of_p=int(pi/3)+1
            note=f"← Q{q_of_p} ends, WD ${wd_amt:,.2f}"
        if de>total_days:
            note+=" (partial)"
        print(f"{pi+1:2d} {ds:3.0f}-{min(de,total_days):<3.0f}  ${start_mtm:9.2f} ${end_cash:9.2f} ${tr_pnl:+9.2f} {n_tr:4d} ${peak:9.2f} ${trough:9.2f} {dd:5.2f}%  {note}")
        p_data.append({'p':pi+1,'start':start_mtm,'end':end_cash,'pnl':tr_pnl,
                       'n':n_tr,'dd':dd,'wd':wd_amt,'peak':peak,'trough':trough})

    # 90-day quarters
    print(f"\n── 90-DAY QUARTERS ──\n")
    print(f"{'Q':>2} {'Days':>9} {'Start$':>10} {'End pre-WD$':>12} {'Profit$':>10} {'WD 75%$':>10} {'Retain$':>10} {'Next Q$':>10} {'MaxDD%':>7} {'#Tr':>5}")
    print("-"*120)
    q_data=[]
    q_next=INITIAL
    for qi in range(n_q):
        ds=qi*QUARTER; de=(qi+1)*QUARTER
        sub=eq[(eq['days']>=ds)&(eq['days']<de)]
        if len(sub)==0: continue
        # Find WD event in this quarter
        wds=ev[(ev['type']=='WD')&(ev['q']==qi+1)]
        if len(wds):
            wd_row=wds.iloc[-1]
            wd_amt=-wd_row['pnl']
            end_pre=wd_row['cash']+wd_amt
            ret_amt=wd_row['pnl']*-1  # =0.25*profit
            # Actually retain = profit - wd
            ret=end_pre-q_next-wd_amt if (end_pre-q_next-wd_amt) > -0.01 else 0.25*(end_pre-q_next)
            # Simpler: end_pre - start - wd = retain
            ret=end_pre-q_next-wd_amt
            next_start=q_next+ret
            is_last=False
        else:
            end_pre=sub.iloc[-1]['cash']
            wd_amt=0; ret=0; next_start=end_pre; is_last=True
        profit=end_pre-q_next
        # Sanity: profit should equal end_pre - start
        peak=sub['mtm'].max(); trough=sub['mtm'].min()
        qdd=(peak-trough)/peak*100 if peak>0 else 0
        tr=ev[(ev['type']=='TRADE')&(ev['q']==qi+1)]
        n_tr=len(tr)
        tag=" (PARTIAL, no WD)" if is_last and de>total_days else (" (final, no WD)" if is_last else "")
        print(f"{qi+1:2d} {ds:3.0f}-{min(de,total_days):<3.0f}  ${q_next:9.2f} ${end_pre:11.2f} ${profit:+9.2f} ${wd_amt:9.2f} ${ret:9.2f} ${next_start:9.2f} {qdd:6.2f}% {n_tr:5d}{tag}")
        q_data.append({'q':qi+1,'start':q_next,'end_pre':end_pre,'profit':profit,
                       'wd':wd_amt,'retain':ret,'next':next_start,'dd':qdd,'trades':n_tr})
        q_next=next_start

    # Totals
    print(f"\n── TOTALS ──\n")
    tot_profit=sum(q['profit'] for q in q_data)
    tot_wd=sum(q['wd'] for q in q_data)
    final=q_data[-1]['next']
    print(f"  Start:                   ${INITIAL:,.2f}")
    print(f"  Total profit (sum of Q): ${tot_profit:,.2f}")
    print(f"  Withdrawn to bank (75%): ${tot_wd:,.2f}")
    print(f"  Final account balance:   ${final:,.2f}")
    print(f"  Cash in hand:            ${tot_wd+final:,.2f}")
    print(f"  Return on $1k:           {(tot_wd+final-INITIAL)/INITIAL*100:.1f}%")
    print(f"  Worst quarter MTM DD:    {max(q['dd'] for q in q_data):.2f}%")
    print(f"  Total trades:            {sum(q['trades'] for q in q_data)}")
    print(f"  Profitable quarters:     {sum(1 for q in q_data if q['profit']>0)}/{len(q_data)}")
    return p_data, q_data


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

    results={}
    for name,tm,rtb in [
        ("V1.2.2 VANILLA", None, False),
        ("V1.2.3 FULL STACK", {1:2.0,3:1.0}, True),
    ]:
        ev,eq=simulate(name,signals,costs,profile,tier_mult=tm,remove_tier_b=rtb)
        p_data,q_data=report(name,ev,eq)
        results[name]={'p':p_data,'q':q_data,'ev':ev,'eq':eq}

    # Head-to-head
    n1=list(results.keys())[0]; n2=list(results.keys())[1]
    q1=results[n1]['q']; q2=results[n2]['q']
    print(f"\n\n{'='*140}")
    print(f"# HEAD-TO-HEAD: {n1}  vs  {n2}")
    print(f"{'='*140}\n")
    print(f"{'Q':>2} {'Days':>9}  {n1+'] Profit':>16} {'DD%':>7}  {n2+'] Profit':>16} {'DD%':>7}  {'Difference':>13}")
    print("-"*100)
    for a,b in zip(q1,q2):
        d=b['profit']-a['profit']
        print(f"{a['q']:2d} {a['q']*90-90:3.0f}-{min(a['q']*90,518):<3.0f}   ${a['profit']:+14,.2f} {a['dd']:6.2f}%   ${b['profit']:+14,.2f} {b['dd']:6.2f}%   ${d:+12,.2f}")
    t1p=sum(q['profit'] for q in q1); t2p=sum(q['profit'] for q in q2)
    t1w=sum(q['wd'] for q in q1); t2w=sum(q['wd'] for q in q2)
    f1=q1[-1]['next']; f2=q2[-1]['next']
    print("-"*100)
    print(f"     Total profit:     ${t1p:>+14,.2f}         ${t2p:>+14,.2f}         ${t2p-t1p:>+12,.2f}")
    print(f"     Withdrawn:        ${t1w:>+14,.2f}         ${t2w:>+14,.2f}")
    print(f"     Final balance:    ${f1:>+14,.2f}         ${f2:>+14,.2f}")
    print(f"     Cash in hand:     ${t1w+f1:>+14,.2f}         ${t2w+f2:>+14,.2f}         ${(t2w+f2)-(t1w+f1):>+12,.2f}")

if __name__=='__main__':
    main()
