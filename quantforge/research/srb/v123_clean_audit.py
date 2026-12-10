"""
Clean audit: event-by-event equity trace.
Every trade and every withdrawal is logged with its timestamp,
then grouped into months. This eliminates the month/Q-boundary display bug.
"""
import os, sys, json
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
INITIAL=1000.0; CB=800.0; BASE_RISK=0.016; QDAYS=90

def eq_now(c,p,close,costs,pf):
    if p is None: return c
    q=p['lots']*(1-pf if p['part'] else 1)
    return c+(close-p['entry'])*p['side']*q*costs.contract_size

def simulate(signals_df,costs,profile,name,tier_mult=None,remove_tier_b=True):
    cash=float(INITIAL); pos=None; events=[]
    rows=list(signals_df.itertuples())
    ta=signals_df['tier'].values.astype(np.int8) if 'tier' in signals_df.columns else np.ones(len(rows),dtype=np.int8)
    qst=rows[0].time; qsb=cash; qp=cash; qmdd=0.0; pf=profile.partial_fraction
    stopped=False

    for k,row in enumerate(rows):
        if stopped: break
        bar_time=row.time; bar_close=row.close

        # Quarter boundary — force close and WD
        dq=(bar_time-qst).total_seconds()/86400
        if dq>=QDAYS:
            if pos is not None:
                s=pos['side']; ex=row.open-s*(costs.spread/2+costs.slippage)
                q=pos['lots']*(1-pf if pos['part'] else 1)
                p=(ex-pos['entry'])*s*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos['rp']+p+pos['swp']
                events.append({'time':bar_time,'type':'TRADE','pnl':tot,'cash_after':cash,'note':f'Q-CLOSE side={s}'})
                pos=None
            q_profit=cash-qsb
            if q_profit>0:
                wd=0.75*q_profit; ret=0.25*q_profit; cash=qsb+ret
                events.append({'time':bar_time,'type':'WITHDRAWAL','pnl':-wd,'cash_after':cash,'note':f'75% of ${q_profit:.2f} profit'})
            else:
                wd=0.0; ret=0.0
            ns=cash; cb_hit=ns<CB
            events.append({'time':bar_time,'type':'Q_RESET','pnl':0,'cash_after':cash,
                           'note':f'Q-end: start=${qsb:.2f} pre-WD=${qsb+q_profit:.2f} profit=${q_profit:.2f} WD=${wd:.2f} retain=${ret:.2f} next=${ns:.2f} DD={qmdd:.2f}%'})
            qsb=ns; qst=bar_time; qp=ns; qmdd=0.0
            if cb_hit: stopped=True; continue

        s=int(getattr(row,'exec_signal',0))

        # Update open position (swaps, exits, trailing)
        if pos is not None:
            sw,se,st=_swap_between(pos['lsc'],bar_time,pos['side'],pos['lots'],costs)
            if sw:
                cash+=sw; pos['swp']+=sw
                events.append({'time':bar_time,'type':'SWAP','pnl':sw,'cash_after':cash,'note':f'swap'})
            pos['bars']+=1; pos['lsc']=bar_time
            side=pos['side']; stop=pos['stop']; tgt=pos['target']
            sh=row.low<=stop if side==1 else row.high>=stop
            th=tgt is not None and (row.high>=tgt if side==1 else row.low<=tgt)
            ex=None; rsn=None
            ir=(profile.rollover_flat_utc_hour is not None and
                bar_time.hour==profile.rollover_flat_utc_hour and
                bar_time.minute==profile.rollover_flat_utc_minute)
            if ir: ex=row.open-side*(costs.spread/2+costs.slippage); rsn='ROLLOVER_FLAT'
            if ex is None and sh: ex=stop-side*costs.slippage; rsn='STOP'
            elif ex is None and th and not pos['part']:
                qa=pos['lots']*pf
                p=(tgt-pos['entry'])*side*qa*costs.contract_size-costs.commission_per_lot*qa
                cash+=p; pos['rp']+=p; pos['part']=True; pos['pb']=k
                if profile.breakeven_r is not None:
                    pos['stop']=pos['entry']+side*profile.breakeven_r*pos['risk']
                pos['ext']=row.high if side==1 else row.low
                events.append({'time':bar_time,'type':'PARTIAL','pnl':p,'cash_after':cash,'note':'partial TP'})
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
                ex=row.close-side*costs.slippage; rsn='MAX_HOLD'
            if ex is None and s==-side and profile.reverse_mode in ('exit_only','reverse'):
                ex=row.open-side*(costs.spread/2+costs.slippage); rsn='OPPOSITE_SIGNAL'
            if ex is not None:
                q=pos['lots']*(1-pf if pos['part'] else 1)
                p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos['rp']+p+pos['swp']
                events.append({'time':bar_time,'type':'TRADE','pnl':tot,'cash_after':cash,'note':f'{rsn} side={side} tier={pos["tier"]}'})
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
                    pos={'side':side,'entry':entry,'t':bar_time,'risk':dist,
                         'stop':entry-side*dist,'target':tgt,'lots':lots,'part':False,
                         'bars':0,'swp':0.0,'rp':0.0,'lsc':bar_time,'pb':0,'ext':entry,'tier':t}

        eq=eq_now(cash,pos,bar_close,costs,pf)
        qp=max(qp,eq)
        if qp>0: qmdd=max(qmdd,(qp-eq)/qp*100)

    if pos is not None:
        row=rows[-1]; side=pos['side']
        ex=row.close-side*costs.slippage
        q=pos['lots']*(1-pf if pos['part'] else 1)
        p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
        cash+=p; tot=pos['rp']+p+pos['swp']
        events.append({'time':row.time,'type':'TRADE','pnl':tot,'cash_after':cash,'note':f'EOD side={side}'})

    return pd.DataFrame(events)

def build_monthly_table(events_df):
    """Given an event log, compute correct monthly start/end including mid-month WDs."""
    df=events_df.copy()
    df['month']=pd.to_datetime(df['time']).dt.strftime('%Y-%m')
    # Build equity point for every event (cash_after is account after the event)
    # Also need month-start equity (last cash_after of previous month, or INITIAL)
    months=sorted(df['month'].unique())
    rows=[]
    prev_end=INITIAL
    for m in months:
        sub=df[df['month']==m]
        # Start of month = end of last month (after all events), or INITIAL
        start_eq=prev_end
        # End of month = last cash_after in this month
        end_eq=sub.iloc[-1]['cash_after']
        # Sum trade P&Ls
        trades=sub[sub['type']=='TRADE']
        n_trades=len(trades)
        trade_pnl=trades['pnl'].sum()
        # Withdrawals in this month
        wds=sub[sub['type']=='WITHDRAWAL']
        wd_total=-wds['pnl'].sum()  # stored as negative
        # Swap/partial
        swap_pnl=sub[sub['type']=='SWAP']['pnl'].sum()
        part_pnl=sub[sub['type']=='PARTIAL']['pnl'].sum()
        # Verify: start + trade_pnl + swap_pnl + part_pnl - WD = end  (approx)
        # Note: partial TPs are already in trade PnL chain via cash tracking, don't double count
        rows.append({'month':m,'start':start_eq,'trades':n_trades,
                     'trade_pnl':trade_pnl,'swaps':swap_pnl,
                     'withdrawal':wd_total,'end':end_eq})
        prev_end=end_eq
    return pd.DataFrame(rows)

def build_quarterly_table(events_df):
    df=events_df.copy()
    # Find Q_RESET events — those define quarter boundaries
    resets=df[df['type']=='Q_RESET']
    # Also first entry is implicit start
    quarters=[]
    q_start_time=df.iloc[0]['time']
    q_start_eq=INITIAL
    trades_before=0
    for _,r in resets.iterrows():
        # All trades between q_start_time and this reset
        mask=(df['time']>q_start_time)&(df['time']<=r['time'])
        sub=df[mask&(df['type']=='TRADE')]
        sw=df[mask&(df['type']=='SWAP')]
        n=len(sub)
        # Parse note to extract profit, wd, retain, next
        # But we can compute directly
        pre_wd=None
        wd_amt=None
        ret_amt=None
        # Find the WITHDRAWAL event right before this Q_RESET (same timestamp)
        same_time=df[df['time']==r['time']]
        wd_row=same_time[same_time['type']=='WITHDRAWAL']
        if len(wd_row):
            wd_amt=-float(wd_row.iloc[0]['pnl'])
            # end_pre_wd = cash_before_wd = cash_after + wd
            end_pre_wd=float(wd_row.iloc[0]['cash_after'])+wd_amt
        else:
            wd_amt=0
            end_pre_wd=float(r['cash_after'])
        profit=end_pre_wd-q_start_eq
        ret_amt=profit-wd_amt if profit>0 else profit
        next_start=float(r['cash_after'])
        quarters.append({'q':len(quarters)+1,'end_time':r['time'],'start':q_start_eq,
                         'end_pre_wd':end_pre_wd,'profit':profit,'wd':wd_amt,
                         'retain':ret_amt,'next_start':next_start,'trades':n})
        q_start_time=r['time']
        q_start_eq=next_start
    # Final partial quarter
    last_reset=resets.iloc[-1]['time'] if len(resets) else df.iloc[0]['time']
    mask=df['time']>last_reset
    sub=df[mask&(df['type']=='TRADE')]
    if len(sub):
        end_eq=df.iloc[-1]['cash_after']
        quarters.append({'q':len(quarters)+1,'end_time':df.iloc[-1]['time'],
                         'start':q_start_eq,'end_pre_wd':end_eq,'profit':end_eq-q_start_eq,
                         'wd':0,'retain':0,'next_start':end_eq,'trades':len(sub),'partial':True})
    return pd.DataFrame(quarters)

def main():
    print("Loading data & building signals...")
    m5=pd.read_csv(os.path.join(DATA,'raw','GOLD m5.txt'),sep='\t')
    m5.columns=['date','time','open','high','low','close','tv','vol','sp']
    m5['time']=pd.to_datetime(m5['date']+' '+m5['time'])
    m5=m5.sort_values('time').reset_index(drop=True)[['time','open','high','low','close']]
    profile=TRIPLE_V1_2_PROFILE(); costs=TRIPLE_V1_2_COSTS()
    signals=build_triple(m5,server_utc_offset_hours=3)
    signals=_apply_rollover_signal_block(signals,profile.rollover_flat_utc_hour,profile.rollover_flat_utc_minute)
    signals=signals.copy(); signals['tier']=classify_tiers(signals,m5)

    for name,tm,rtb in [
        ("V1.2.2 VANILLA", None, False),
        ("V1.2.3 FULL STACK (A=2.0x, C=1.0x)", {1:2.0,3:1.0}, True),
    ]:
        print(f"\n{'#'*130}")
        print(f"# {name}")
        print(f"{'#'*130}")
        ev=simulate(signals,costs,profile,name,tier_mult=tm,remove_tier_b=rtb)

        mdf=build_monthly_table(ev)
        qdf=build_quarterly_table(ev)

        print(f"\n=== MONTH-BY-MONTH (corrected, showing mid-month WDs) ===")
        print(f"{'Month':10s} {'Start $':>10s} {'Trades':>6s} {'Trade P&L':>11s} {'Swaps $':>9s} {'WD $':>10s} {'End $':>10s}")
        print("-"*75)
        for _,r in mdf.iterrows():
            print(f"{r['month']:10s} ${r['start']:9.2f} {r['trades']:6d} ${r['trade_pnl']:+10.2f} ${r['swaps']:+8.2f} ${r['withdrawal']:9.2f} ${r['end']:9.2f}")
        total_trades=int(mdf['trades'].sum())
        total_pnl=mdf['trade_pnl'].sum()+mdf['swaps'].sum()
        total_wd=mdf['withdrawal'].sum()
        final=mdf.iloc[-1]['end']
        print("-"*75)
        print(f"{'TOTAL':10s} {'':10s} {total_trades:6d} ${total_pnl:+10.2f} {'':9s} ${total_wd:9.2f} ${final:9.2f}")
        print(f"  Cash in hand (final + WD): ${final+total_wd:,.2f}")

        print(f"\n=== QUARTER-BY-QUARTER ===")
        print(f"{'Q':>2} {'End date':19s} {'Start $':>10s} {'End(pre-WD)$':>12s} {'Profit $':>10s} {'WD 75% $':>10s} {'Retain $':>10s} {'Next Q $':>10s} {'Trades':>7s}")
        print("-"*105)
        for _,q in qdf.iterrows():
            tag=" (PARTIAL)" if q.get('partial',False) else ""
            print(f"{int(q['q']):2d} {str(pd.Timestamp(q['end_time']))[:19]:19s} ${q['start']:9.2f} ${q['end_pre_wd']:11.2f} "
                  f"${q['profit']:+9.2f} ${q['wd']:9.2f} ${q['retain']:9.2f} ${q['next_start']:9.2f} {int(q['trades']):7d}{tag}")
        print("-"*105)
        t_profit=qdf['profit'].sum()
        t_wd=qdf['wd'].sum()
        t_final=qdf.iloc[-1]['next_start']
        print(f"  TOTAL: profit=${t_profit:,.2f}  withdrawn=${t_wd:,.2f}  final=${t_final:,.2f}  cash in hand=${t_wd+t_final:,.2f}")

        # Verify math
        print(f"\n=== VERIFICATION ===")
        ok=True
        prev=None
        for _,q in qdf.iterrows():
            if not q.get('partial',False):
                exp_wd=0.75*q['profit'] if q['profit']>0 else 0
                exp_ret=0.25*q['profit'] if q['profit']>0 else 0
                exp_next=q['start']+exp_ret
                if abs(q['wd']-exp_wd)>0.01 or abs(q['retain']-exp_ret)>0.01 or abs(q['next_start']-exp_next)>0.01:
                    print(f"  ❌ Q{int(q['q'])}: MATH ERROR")
                    ok=False
                else:
                    print(f"  ✓ Q{int(q['q'])}: ${q['start']:.2f} + ${q['profit']:+.2f} → WD ${exp_wd:.2f}, retain ${exp_ret:.2f}, next ${exp_next:.2f}")
            # Chain: next quarter's start must equal this quarter's next_start
            if prev is not None and abs(q['start']-prev)>0.01 and not q.get('partial',False):
                print(f"  ❌ Q{int(q['q'])} start ${q['start']:.2f} != previous next ${prev:.2f}")
                ok=False
            prev=q['next_start']
        if ok: print(f"  ✅ ALL QUARTER CHAIN AND 75/25 SPLITS CORRECT")

        # Verify monthly sums add to quarterly
        print(f"\n=== MONTHLY vs QUARTERLY CROSS-CHECK ===")
        q_ends=[pd.Timestamp(t).tz_localize(None) for t in qdf['end_time']]
        first_time=pd.Timestamp(ev.iloc[0]['time']).tz_localize(None)
        q_starts=[first_time]+q_ends[:-1]
        ev['time_naive']=pd.to_datetime(ev['time']).dt.tz_localize(None)
        for qi,(qs,qe) in enumerate(zip(q_starts,q_ends)):
            months_in_q=[]
            for _,mr in mdf.iterrows():
                m_start=pd.Timestamp(mr['month']+'-01')
                m_end=m_start+pd.offsets.MonthEnd(0)
                if m_end>=qs and m_start<=qe:
                    months_in_q.append(mr['month'])
            trade_pnl_in_q=ev[(ev['time_naive']>qs)&(ev['time_naive']<=qe)&(ev['type']=='TRADE')]['pnl'].sum()
            swap_pnl_in_q=ev[(ev['time_naive']>qs)&(ev['time_naive']<=qe)&(ev['type']=='SWAP')]['pnl'].sum()
            total_pnl_check=trade_pnl_in_q+swap_pnl_in_q
            qp=float(qdf.iloc[qi]['profit'])
            print(f"  Q{qi+1} ({', '.join(months_in_q)}): "
                  f"Q-start=${qdf.iloc[qi]['start']:.2f} Q-end=${qdf.iloc[qi]['end_pre_wd']:.2f}  "
                  f"Q-profit=${qp:,.2f}  sum of trade P&L in Q=${trade_pnl_in_q:,.2f}  "
                  f"match={'✓' if abs(total_pnl_check-qp)<0.5 else '❌'}")

        # Save events for inspection
        out=os.path.join(BASE,f'events_{name.split()[0].replace(".","_")}.csv')
        ev.to_csv(out,index=False)
        print(f"\n  Full event log saved to {out}")

if __name__=='__main__':
    main()
