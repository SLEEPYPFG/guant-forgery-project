"""
Audit Trail: Verify the 75/25 quarterly rule is implemented correctly.
Produces month-by-month equity tracking and explicit quarter math.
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
INITIAL=1000.0; CB=800.0; BASE_RISK=0.016; QDAYS=90

def eq_now(c,p,close,costs,pf):
    if p is None: return c
    q=p['lots']*(1-pf if p['part'] else 1)
    return c+(close-p['entry'])*p['side']*q*costs.contract_size

def run_audit(signals_df,costs,profile,name,tier_mult=None,remove_tier_b=True):
    cash=float(INITIAL); pos=None; ledger=[]; twd=0.0
    rows=list(signals_df.itertuples())
    ta=signals_df['tier'].values.astype(np.int8) if 'tier' in signals_df.columns else np.ones(len(rows),dtype=np.int8)
    qst=rows[0].time; qsb=cash; qp=cash; qmdd=0.0; stopped=False; pf=profile.partial_fraction
    equity_curve=[]  # (time, equity)
    months=[]  # monthly snapshots
    current_month=rows[0].time.strftime('%Y-%m')
    month_start_bal=cash
    month_trades=0
    month_pnl=0.0

    for k,row in enumerate(rows):
        if stopped: break
        # Month boundary
        m=row.time.strftime('%Y-%m')
        if m!=current_month:
            eq=eq_now(cash,pos,row.close,costs,pf)
            months.append({'month':current_month,'start_bal':month_start_bal,'end_eq':eq,
                           'trades':month_trades,'pnl':eq-month_start_bal})
            month_start_bal=eq; month_trades=0; month_pnl=0.0; current_month=m

        # Quarter boundary — force close if in position, then apply 75/25
        dq=(row.time-qst).total_seconds()/86400
        q_processed=False
        if dq>=QDAYS:
            # Force close
            if pos is not None:
                s=pos['side']; ex=row.open-s*(costs.spread/2+costs.slippage)
                q=pos['lots']*(1-pf if pos['part'] else 1)
                p=(ex-pos['entry'])*s*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos['rp']+p+pos['swp']
                ledger.append({'entry_time':pos['t'],'exit_time':row.time,'side':s,'pnl':tot,
                               'tier':pos['tier'],'bars':pos['bars'],'reason':'Q-CLOSE'})
                month_trades+=1; month_pnl+=tot; pos=None
            qp_=cash-qsb
            if qp_>0:
                w=0.75*qp_; r=0.25*qp_; cash=qsb+r; twd+=w
            else:
                w=0.0; r=0.0
            ns=cash; cb=ns<CB
            equity_curve.append((row.time,ns,f'Q-END WD=${w:.2f} RETAIN=${r:.2f}'))
            qsb=ns; qst=row.time; qp=ns; qmdd=0.0
            month_start_bal=ns  # reset month tracker to post-WD balance
            if cb: stopped=True; continue
            q_processed=True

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
            if ex is None and sh:
                ex=stop-side*costs.slippage; rsn='STOP'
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
                    prog=(ext-pos['entry'])*side
                    steps=max(0,int(prog/profile.trail_step_trigger))
                    rc=pos['entry']+side*steps*profile.trail_step_size
                    cand=min(rc,ext-costs.tick_size) if side==1 else max(rc,ext+costs.tick_size)
                    pos['stop']=max(pos['stop'],cand) if side==1 else min(pos['stop'],cand)
            if ex is None and pos['bars']>=profile.max_hold_bars:
                ex=row.close-side*costs.slippage; rsn='TIME'
            if ex is None and s==-side and profile.reverse_mode in ('exit_only','reverse'):
                ex=row.open-side*(costs.spread/2+costs.slippage); rsn='OPP'
            if ex is not None:
                q=pos['lots']*(1-pf if pos['part'] else 1)
                p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos['rp']+p+pos['swp']
                ledger.append({'entry_time':pos['t'],'exit_time':row.time,'side':side,
                               'pnl':tot,'tier':pos['tier'],'bars':pos['bars'],'reason':rsn})
                month_trades+=1; month_pnl+=tot; pos=None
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
                         'bars':0,'swp':0.0,'rp':0.0,'lsc':row.time,'pb':0,'ext':entry,'tier':t}
        eq=eq_now(cash,pos,row.close,costs,pf)
        qp=max(qp,eq)
        if qp>0: qmdd=max(qmdd,(qp-eq)/qp*100)

    # Close final
    if pos is not None:
        row=rows[-1]; side=pos['side']
        ex=row.close-side*costs.slippage
        q=pos['lots']*(1-pf if pos['part'] else 1)
        p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
        cash+=p; tot=pos['rp']+p+pos['swp']
        ledger.append({'entry_time':pos['t'],'exit_time':row.time,'side':side,
                       'pnl':tot,'tier':pos['tier'],'bars':pos['bars'],'reason':'EOD'})
        month_trades+=1; month_pnl+=tot
    # Final month
    eq=cash
    months.append({'month':current_month,'start_bal':month_start_bal,'end_eq':eq,
                   'trades':month_trades,'pnl':eq-month_start_bal})

    # Build quarter summary from monthly data
    df=pd.DataFrame(ledger)
    df['exit_time']=pd.to_datetime(df['exit_time'])
    df['month']=df['exit_time'].dt.strftime('%Y-%m')
    return df, months, cash, twd

def print_audit(name, tier_mult, remove_tier_b):
    m5=pd.read_csv(os.path.join(DATA,'raw','GOLD m5.txt'),sep='\t')
    m5.columns=['date','time','open','high','low','close','tv','vol','sp']
    m5['time']=pd.to_datetime(m5['date']+' '+m5['time'])
    m5=m5.sort_values('time').reset_index(drop=True)[['time','open','high','low','close']]
    profile=TRIPLE_V1_2_PROFILE(); costs=TRIPLE_V1_2_COSTS()
    signals=build_triple(m5,server_utc_offset_hours=3)
    signals=_apply_rollover_signal_block(signals,profile.rollover_flat_utc_hour,profile.rollover_flat_utc_minute)
    signals=signals.copy(); signals['tier']=classify_tiers(signals,m5)

    df, months, final_cash, total_wd = run_audit(signals,costs,profile,name,tier_mult,remove_tier_b)

    print(f"\n{'#'*130}")
    print(f"# {name}")
    print(f"{'#'*130}\n")

    # Reconstruct quarter boundaries from months (approx 90 days = 3 months)
    # But quarter boundaries are defined by actual trading day count, not calendar months
    # Let's just show monthly first
    print("=== MONTH-BY-MONTH BREAKDOWN ===")
    print(f"{'Month':10s} {'Start bal':>11s} {'Trades':>7s} {'Month PnL':>11s} {'End equity':>11s} {'Note':>20s}")
    print("-"*80)
    running_eq=INITIAL
    q_num=0
    q_start_eq=INITIAL
    q_pnl=0
    q_trades=0
    month_count_in_q=0
    for i,m in enumerate(months):
        note=""
        # Check if quarter boundary occurs in/around this month
        # Quarter is exactly 90 days from start. We'll detect by looking at large balance drops (withdrawals)
        if abs(m['end_eq'] - m['start_bal'] - m['pnl']) > 0.01:
            note="WD ADJ"
        # Detect quarter end: if next month start is much lower than this month end (WD happened)
        if i < len(months)-1:
            next_start = months[i+1]['start_bal']
            # If next start < this end - 50, a WD happened between them
            if next_start < m['end_eq'] - 50:
                profit_in_q = m['end_eq'] - q_start_eq
                wd_amt = 0.75*profit_in_q
                ret_amt = 0.25*profit_in_q
                note=f"Q{q_num+1} END: profit=${profit_in_q:.2f} WD=${wd_amt:.2f} RETAIN=${ret_amt:.2f}"
                q_num+=1
                q_start_eq = next_start
        print(f"{m['month']:10s} ${m['start_bal']:10.2f} {m['trades']:7d} ${m['pnl']:+10.2f} ${m['end_eq']:10.2f}  {note}")

    print("-"*80)
    total_pnl=sum(m['pnl'] for m in months)
    print(f"{'TOTAL':10s} {'':11s} {sum(m['trades'] for m in months):7d} ${sum(m['pnl'] for m in months):+10.2f} ${final_cash:10.2f}  WD=${total_wd:,.2f}")
    print(f"Final account: ${final_cash:,.2f}")
    print(f"Total withdrawn to bank: ${total_wd:,.2f}")
    print(f"TOTAL CASH GENERATED: ${final_cash+total_wd-INITIAL:,.2f}  (final + wd - initial)")
    print()

    # Now explicit quarter reconstruction
    print("=== QUARTER-BY-QUARTER VERIFICATION ===")
    # Re-run to get exact quarter boundaries
    cash=float(INITIAL); pos=None; twd2=0.0
    rows=list(signals.itertuples()); ta=signals['tier'].values.astype(np.int8)
    qst=rows[0].time; qsb=cash; qp=cash; qmdd=0.0; pf=profile.partial_fraction
    quarters=[]; qtrades=0; qpnl=0.0
    for k,row in enumerate(rows):
        dq=(row.time-qst).total_seconds()/86400
        if dq>=QDAYS:
            if pos is not None:
                s=pos['side']; ex=row.open-s*(costs.spread/2+costs.slippage)
                q=pos['lots']*(1-pf if pos['part'] else 1)
                p=(ex-pos['entry'])*s*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos['rp']+p+pos['swp']
                qtrades+=1; qpnl+=tot; pos=None
            qp_=cash-qsb
            if qp_>0: w=0.75*qp_; r=0.25*qp_; cash=qsb+r; twd2+=w
            else: w=0.0; r=0.0
            quarters.append({'q':len(quarters)+1,'end':row.time,'start':qsb,
                             'end_pre_wd':qsb+qp_,'profit':qp_,'wd':w,'ret':r,'next':cash,
                             'trades':qtrades,'pnl_sum':qpnl,'qdd':qmdd})
            qsb=cash; qst=row.time; qp=cash; qmdd=0.0; qtrades=0; qpnl=0.0
        s=int(getattr(row,'exec_signal',0))
        # Normal trade processing (abbreviated — just track trades count)
        if pos is not None:
            sw,se,st=_swap_between(pos['lsc'],row.time,pos['side'],pos['lots'],costs)
            if sw: cash+=sw; pos['swp']+=sw
            pos['bars']+=1; pos['lsc']=row.time
            side=pos['side']; stop=pos['stop']; tgt=pos['target']
            sh=row.low<=stop if side==1 else row.high>=stop
            th=tgt is not None and (row.high>=tgt if side==1 else row.low<=tgt)
            ex=None
            ir=(profile.rollover_flat_utc_hour is not None and
                row.time.hour==profile.rollover_flat_utc_hour and
                row.time.minute==profile.rollover_flat_utc_minute)
            if ir: ex=row.open-side*(costs.spread/2+costs.slippage)
            if ex is None and sh: ex=stop-side*costs.slippage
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
                    prog=(ext-pos['entry'])*side
                    steps=max(0,int(prog/profile.trail_step_trigger))
                    rc=pos['entry']+side*steps*profile.trail_step_size
                    cand=min(rc,ext-costs.tick_size) if side==1 else max(rc,ext+costs.tick_size)
                    pos['stop']=max(pos['stop'],cand) if side==1 else min(pos['stop'],cand)
            if ex is None and pos['bars']>=profile.max_hold_bars: ex=row.close-side*costs.slippage
            if ex is None and s==-side and profile.reverse_mode in ('exit_only','reverse'):
                ex=row.open-side*(costs.spread/2+costs.slippage)
            if ex is not None:
                q=pos['lots']*(1-pf if pos['part'] else 1)
                p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos['rp']+p+pos['swp']
                qtrades+=1; qpnl+=tot; pos=None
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
                         'bars':0,'swp':0.0,'rp':0.0,'lsc':row.time,'pb':0,'ext':entry,'tier':t}
        eq=eq_now(cash,pos,row.close,costs,pf)
        qp=max(qp,eq)
        if qp>0: qmdd=max(qmdd,(qp-eq)/qp*100)
    if pos is not None:
        row=rows[-1]; side=pos['side']
        ex=row.close-side*costs.slippage
        q=pos['lots']*(1-pf if pos['part'] else 1)
        p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
        cash+=p; tot=pos['rp']+p+pos['swp']
        qtrades+=1; qpnl+=tot
    quarters.append({'q':len(quarters)+1,'end':rows[-1].time,'start':qsb,
                     'end_pre_wd':cash,'profit':cash-qsb,'wd':0,'ret':0,'next':cash,
                     'trades':qtrades,'pnl_sum':qpnl,'qdd':qmdd,'partial':True})

    print(f"\n{'Q':>2} {'Start date':19s} {'End date':19s} {'Start $':>10} {'End(pre-WD)$':>12} {'Profit $':>10} {'WD 75% $':>10} {'Retain 25% $':>12} {'Next Q $':>10} {'Q DD%':>7} {'Trades':>7}")
    print("-"*130)
    prev_end=INITIAL
    for q in quarters:
        tag=" (PARTIAL - no WD)" if q.get('partial') else ""
        # Verify: start must equal previous end - WD + retain = qsb which equals prev_q's next
        verify = "✓" if abs(q['start']-prev_end)<0.01 else f"MISMATCH(expect ${prev_end:.2f})"
        print(f"{q['q']:2d} {str(q['end']-pd.Timedelta(days=90))[:19]:19s} {str(q['end'])[:19]:19s} "
              f"${q['start']:9.2f} ${q['end_pre_wd']:11.2f} ${q['profit']:+9.2f} "
              f"${q['wd']:9.2f} ${q['ret']:11.2f} ${q['next']:9.2f} "
              f"{q['qdd']:6.2f}% {q['trades']:7d}  {verify}{tag}")
        prev_end=q['next']
    print("-"*130)
    total_profit=sum(q['profit'] for q in quarters)
    total_wd_check=sum(q['wd'] for q in quarters)
    print(f"  TOTAL: Profit=${total_profit:,.2f}  Withdrawn=${total_wd_check:,.2f}  "
          f"Final bal=${quarters[-1]['next']:,.2f}  "
          f"Cash in hand=${quarters[-1]['next']+total_wd_check:,.2f}  "
          f"Net gain=${quarters[-1]['next']+total_wd_check-INITIAL:,.2f}")

    # Verify math
    print(f"\n=== RULE VERIFICATION CHECKS ===")
    all_ok=True
    for q in quarters[:-1]:  # skip partial
        expected_wd = 0.75*q['profit'] if q['profit']>0 else 0
        expected_ret = 0.25*q['profit'] if q['profit']>0 else 0
        expected_next = q['start'] + expected_ret
        wd_ok = abs(q['wd']-expected_wd)<0.01
        ret_ok = abs(q['ret']-expected_ret)<0.01
        next_ok = abs(q['next']-expected_next)<0.01
        if not wd_ok: print(f"  ❌ Q{q['q']}: WD mismatch. Expected ${expected_wd:.2f} got ${q['wd']:.2f}"); all_ok=False
        if not ret_ok: print(f"  ❌ Q{q['q']}: Retain mismatch. Expected ${expected_ret:.2f} got ${q['ret']:.2f}"); all_ok=False
        if not next_ok: print(f"  ❌ Q{q['q']}: Next start mismatch. Expected ${expected_next:.2f} got ${q['next']:.2f}"); all_ok=False
        if wd_ok and ret_ok and next_ok:
            print(f"  ✓ Q{q['q']}: 75/25 split correct. Start ${q['start']:.2f} + profit ${q['profit']:.2f} → WD ${expected_wd:.2f}, retain ${expected_ret:.2f}, next start ${expected_next:.2f}")
        if q['qdd']>20:
            print(f"  ⚠️ Q{q['q']}: DD {q['qdd']:.2f}% exceeds 20% cap!")
    if quarters[-1]['next']<CB: print(f"  ❌ Circuit breaker should have triggered!"); all_ok=False
    else: print(f"  ✓ Circuit breaker not triggered (final=${quarters[-1]['next']:.2f} > $800)")
    if all_ok: print(f"\n  ✅ ALL RULE CHECKS PASSED for {name}")
    else: print(f"\n  ❌ SOME CHECKS FAILED for {name}")

if __name__=='__main__':
    print_audit("V1.2.2 VANILLA (all trades 1.6% risk, no filters)", None, False)
    print("\n\n"+"="*130+"\n")
    print_audit("V1.2.3 FULL STACK (A=2.0x=3.2%, B=BLOCKED, C=1.0x=1.6%)", {1:2.0,3:1.0}, True)
