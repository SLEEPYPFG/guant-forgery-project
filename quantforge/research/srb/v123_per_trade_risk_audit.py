"""
Per-trade risk audit for V1.2.3 Full Stack.

User flagged: avg loss ~$98 = nearly 10% of $1,000 starting balance.
We need to answer:
  1. Is that $98 taken when balance IS $1,000, or is it inflated by compounding
     (i.e. losses grow with account size, which is correct behavior)?
  2. What is loss as % of EQUITY AT TIME OF TRADE for every trade?
  3. Does any single trade lose more than the intended risk budget (3.2% Tier A,
     1.6% Tier C)?
  4. What does the distribution look like (mean/median/p95/p99/max)?
  5. Are there any "rogue" losses that break the risk model (slippage, gaps,
     rollover surprises)?
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
from core.canonical_runs import (TRIPLE_V1_2_PROFILE, TRIPLE_V1_2_COSTS,
                                 _apply_rollover_signal_block,
                                 TRIPLE_V1_2_3_FULL_MONEY_MANAGER)
from core.triple_v1_2 import build as build_triple
from core.conviction_filters import classify_tiers
from core.execution_lab import _distance, _swap_between

BASE=os.path.dirname(os.path.abspath(__file__))
DATA=os.path.join(BASE,'..','..','data')

def run_full_with_tracking(period_days=90):
    m5=pd.read_csv(os.path.join(DATA,'raw','GOLD m5.txt'),sep='\t')
    m5.columns=['date','time','open','high','low','close','tv','vol','sp']
    m5['time']=pd.to_datetime(m5['date']+' '+m5['time'])
    m5=m5.sort_values('time').reset_index(drop=True)[['time','open','high','low','close']]

    profile=TRIPLE_V1_2_PROFILE(); costs=TRIPLE_V1_2_COSTS()
    signals=build_triple(m5,server_utc_offset_hours=3)
    signals=_apply_rollover_signal_block(signals,profile.rollover_flat_utc_hour,profile.rollover_flat_utc_minute)
    signals=signals.copy(); signals['tier']=classify_tiers(signals,m5)

    # replicate run_with_money_manager but track equity-at-entry per trade
    mmc=TRIPLE_V1_2_3_FULL_MONEY_MANAGER(initial_equity=1000.0)
    cash=float(mmc.initial_equity); initial=cash
    pos=None; ledger=[]; eq=[]
    rows=list(signals.itertuples())
    ta=signals['tier'].values.astype(np.int8)
    pf=profile.partial_fraction
    t0=rows[0].time; pst=t0; psb=cash; p_peak=cash; p_mdd=0.0; pi=0
    total_wd=0.0; stopped=False

    for k,row in enumerate(rows):
        if stopped: break
        bt=row.time; dp=(bt-pst).total_seconds()/86400.0
        if dp>=mmc.period_days:
            if pos is not None:
                s=pos['side']; ex=row.open-s*(costs.spread/2+costs.slippage)
                q=pos['lots']*(1-pf if pos.get('part') else 1)
                p=(ex-pos['entry'])*s*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos.get('rp',0)+p+pos.get('swp',0)
                ledger.append({'entry_time':pos['t'],'exit_time':bt,'side':s,'pnl':tot,
                               'tier':pos['tier'],'bars':pos['bars'],'reason':'period_close',
                               'period':pi,'equity_at_entry':pos['equity_at_entry'],
                               'intended_risk_dol':pos['intended_risk_dol'],
                               'intended_risk_pct':pos['intended_risk_pct'],
                               'lots':pos['lots'],'entry_price':pos['entry'],'exit_price':ex})
                pos=None
            pp_=cash-psb
            if pp_>0:
                w=mmc.wd_fraction*pp_; r=mmc.retain_fraction*pp_; cash=psb+r; total_wd+=w
            else: w=0.0; r=0.0
            pi+=1; psb=cash; pst=bt; p_peak=cash; p_mdd=0.0
            if cash<mmc.circuit_brake_pct*initial: stopped=True; continue

        sig=int(getattr(row,'exec_signal',0))
        if pos is not None:
            sw,_,_=_swap_between(pos['lsc'],bt,pos['side'],pos['lots'],costs)
            if sw: cash+=sw; pos['swp']+=sw
            pos['bars']+=1; pos['lsc']=bt
            side=pos['side']; stop=pos['stop']; tgt=pos['target']
            sh=row.low<=stop if side==1 else row.high>=stop
            th=tgt is not None and (row.high>=tgt if side==1 else row.low<=tgt)
            ex=None; rsn=None
            ir=(profile.rollover_flat_utc_hour is not None and
                bt.hour==profile.rollover_flat_utc_hour and
                bt.minute==profile.rollover_flat_utc_minute)
            if ir: ex=row.open-side*(costs.spread/2+costs.slippage); rsn='rollover_flat'
            if ex is None and sh:
                ex=stop-side*costs.slippage; rsn='stop_tie' if th else 'stop'
            elif ex is None and th and not pos.get('part'):
                qa=pos['lots']*pf
                p=(tgt-pos['entry'])*side*qa*costs.contract_size-costs.commission_per_lot*qa
                cash+=p; pos['rp']+=p; pos['part']=True; pos['pb']=k
                if profile.breakeven_r is not None:
                    pos['stop']=pos['entry']+side*profile.breakeven_r*pos['risk']
                pos['ext']=row.high if side==1 else row.low
            elif ex is None and pos.get('part') and profile.trail_mode!='none':
                ext=max(pos['ext'],row.high) if side==1 else min(pos['ext'],row.low)
                pos['ext']=ext
                if k-pos['pb']>=profile.trail_delay_bars:
                    if profile.trail_mode=='step':
                        prog=(ext-pos['entry'])*side
                        steps=max(0,int(prog/profile.trail_step_trigger))
                        rc=pos['entry']+side*steps*profile.trail_step_size
                        cand=min(rc,ext-costs.tick_size) if side==1 else max(rc,ext+costs.tick_size)
                    else: cand=row.close-side*row.atr*profile.trail_atr_mult
                    pos['stop']=max(pos['stop'],cand) if side==1 else min(pos['stop'],cand)
            if ex is None and pos['bars']>=profile.max_hold_bars:
                ex=row.close-side*costs.slippage; rsn='time'
            if ex is None and sig==-side and profile.reverse_mode in ('exit_only','reverse'):
                ex=row.open-side*(costs.spread/2+costs.slippage); rsn='opposite'
            if ex is not None:
                q=pos['lots']*(1-pf if pos.get('part') else 1)
                p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos.get('rp',0)+p+pos.get('swp',0)
                ledger.append({'entry_time':pos['t'],'exit_time':bt,'side':side,'pnl':tot,
                               'tier':pos['tier'],'bars':pos['bars'],'reason':rsn,'period':pi,
                               'equity_at_entry':pos['equity_at_entry'],
                               'intended_risk_dol':pos['intended_risk_dol'],
                               'intended_risk_pct':pos['intended_risk_pct'],
                               'lots':pos['lots'],'entry_price':pos['entry'],'exit_price':ex})
                pos=None
        elif sig and pd.notna(row.atr):
            side=sig; t=int(ta[k]); take=not (t==2)  # Tier B blocked
            if take:
                if t==0: t=3
                dist=_distance(row,side,profile)
                mult=mmc.tier_mult.get(t,1.0)
                if mult>0:
                    rd=cash*mmc.base_risk_pct*mult
                    lots=max(0.01,rd/(dist*costs.contract_size))
                    entry=row.open+side*(costs.spread/2+costs.slippage)
                    tgt=None if profile.target_mode=='none' else entry+side*(
                        profile.target_value if profile.target_mode=='fixed'
                        else profile.target_value*dist)
                    intended_risk_pct=mmc.base_risk_pct*mult
                    intended_risk_dol=cash*intended_risk_pct
                    pos={'side':side,'entry':entry,'t':bt,'risk':dist,
                         'stop':entry-side*dist,'target':tgt,'lots':lots,'part':False,
                         'bars':0,'swp':0.0,'rp':0.0,'lsc':bt,'pb':0,'ext':entry,'tier':t,
                         'equity_at_entry':cash,'intended_risk_dol':intended_risk_dol,
                         'intended_risk_pct':intended_risk_pct}
        if pos is None: mtm=cash
        else:
            qty=pos['lots']*(1-pf if pos.get('part') else 1)
            mtm=cash+(row.close-pos['entry'])*pos['side']*qty*costs.contract_size
        p_peak=max(p_peak,mtm)
        if p_peak>0: p_mdd=max(p_mdd,(p_peak-mtm)/p_peak*100)
        eq.append({'time':bt,'cash':cash,'mtm':mtm,'period':pi})
    if pos is not None:
        row=rows[-1]; bt=row.time; side=pos['side']; ex=row.close-side*costs.slippage
        q=pos['lots']*(1-pf if pos.get('part') else 1)
        p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
        cash+=p; tot=pos.get('rp',0)+p+pos.get('swp',0)
        ledger.append({'entry_time':pos['t'],'exit_time':bt,'side':side,'pnl':tot,
                       'tier':pos['tier'],'bars':pos['bars'],'reason':'eod','period':pi,
                       'equity_at_entry':pos['equity_at_entry'],
                       'intended_risk_dol':pos['intended_risk_dol'],
                       'intended_risk_pct':pos['intended_risk_pct'],
                       'lots':pos['lots'],'entry_price':pos['entry'],'exit_price':ex})
    tr=pd.DataFrame(ledger); eq=pd.DataFrame(eq)
    return tr,eq,cash,total_wd

def main():
    print("Running V1.2.3 Full Stack with per-trade equity tracking...")
    tr,eq,fc,tw=run_full_with_tracking()
    tp=tw+fc-1000.0
    print(f"  Trades: {len(tr)}, Withdrawn: ${tw:,.2f}, Final: ${fc:,.2f}, Total profit: ${tp:,.2f}")
    print()

    tr['pnl_pct_equity']=tr['pnl']/tr['equity_at_entry']*100
    wins=tr[tr.pnl>0]; losses=tr[tr.pnl<=0]

    print("="*120)
    print("PER-TRADE RISK AUDIT — V1.2.3 Full Stack (A=2.0× Tier A = 3.2%, C=1.0× = 1.6%, Tier B blocked)")
    print("="*120)
    print()
    print(f"  Intended per-trade risk budget:")
    print(f"    Tier A: 3.2% of current equity")
    print(f"    Tier B: 0% (blocked)")
    print(f"    Tier C: 1.6% of current equity")
    print()

    # Overall P&L distribution
    print("  ── OVERALL P&L DISTRIBUTION (as % of equity at trade entry) ──")
    print(f"    Avg win:  ${wins.pnl.mean():>8.2f}  ({wins.pnl_pct_equity.mean():.2f}% of equity)")
    print(f"    Avg loss: ${losses.pnl.mean():>8.2f}  ({losses.pnl_pct_equity.mean():.2f}% of equity)")
    print(f"    Median win:  ${wins.pnl.median():>8.2f}  ({wins.pnl_pct_equity.median():.2f}%)")
    print(f"    Median loss: ${losses.pnl.median():>8.2f}  ({losses.pnl_pct_equity.median():.2f}%)")
    print(f"    Largest win: ${wins.pnl.max():>8.2f}  ({wins.pnl_pct_equity.max():.2f}%)")
    print(f"    Largest loss:${losses.pnl.min():>8.2f}  ({losses.pnl_pct_equity.min():.2f}%)")
    print(f"    p95 loss:    ${losses.pnl.quantile(0.05):>8.2f}  ({losses.pnl_pct_equity.quantile(0.05):.2f}%)")
    print(f"    p99 loss:    ${losses.pnl.quantile(0.01):>8.2f}  ({losses.pnl_pct_equity.quantile(0.01):.2f}%)")
    print()

    # By tier
    print("  ── BY TIER ──")
    for t in [1,3]:
        sub=tr[tr.tier==t]
        sw=sub[sub.pnl>0]; sl=sub[sub.pnl<=0]
        print(f"    Tier {t} ({len(sub)} trades): intended risk {mmc_pct_for_tier(t):.1f}%")
        print(f"      Trades: {len(sub)}, WR: {len(sw)/len(sub)*100:.1f}%")
        print(f"      Avg win ${sw.pnl.mean():.2f} ({sw.pnl_pct_equity.mean():.2f}%), Avg loss ${sl.pnl.mean():.2f} ({sl.pnl_pct_equity.mean():.2f}%)")
        print(f"      Max loss ${sl.pnl.min():.2f} ({sl.pnl_pct_equity.min():.2f}% of eq at entry)")
        print(f"      Realized loss vs intended: mean {(sl.pnl/sl.intended_risk_dol).mean():.2f}× intended risk (should be ~1.0 for stop hits, less for runners)")
    print()

    # Loss size check — are losses exceeding intended risk budget?
    # intended_risk_dol is the planned stop distance. Losses shouldn't exceed that by more than slippage.
    losses_only=losses.copy()
    losses_only['realized_vs_intended']=(-losses_only.pnl)/losses_only['intended_risk_dol']
    print("  ── LOSS SIZING CHECK (realized loss / intended risk dollar) ──")
    print(f"    Mean ratio:   {losses_only['realized_vs_intended'].mean():.2f}× (1.0 = perfect stop)")
    print(f"    Median ratio: {losses_only['realized_vs_intended'].median():.2f}×")
    print(f"    Max ratio:    {losses_only['realized_vs_intended'].max():.2f}×")
    big=losses_only[losses_only['realized_vs_intended']>1.5]
    print(f"    Trades exceeding 1.5× intended stop: {len(big)} / {len(losses_only)}")
    if len(big)>0:
        print(f"      Reasons: {big.reason.value_counts().to_dict()}")
        print(f"      Worst 5:")
        for _,r in big.nsmallest(5,'pnl').iterrows():
            print(f"        {r.entry_time} tier {r.tier} pnl ${r.pnl:.2f} intended ${r.intended_risk_dol:.2f} ratio {r.realized_vs_intended:.2f}× reason={r.reason}")
    print()

    # Equivalent to: how many trades lost more than 3% of account in a single hit?
    big_pct=losses_only[losses_only.pnl_pct_equity<-3]
    print(f"  ── SINGLE-TRADE LOSS > 3% OF EQUITY: {len(big_pct)} trades ──")
    for _,r in big_pct.nsmallest(10,'pnl_pct_equity').iterrows():
        print(f"    {r.entry_time} tier {r.tier} eq@entry ${r.equity_at_entry:.2f} lost ${-r.pnl:.2f} = {-r.pnl_pct_equity:.2f}% reason={r.reason}")
    print()

    # Consecutive loss analysis
    print("  ── CONSECUTIVE LOSS ANALYSIS ──")
    max_consec=0; cur=0; consec_series=[]; cur_start=None
    worst_run=[]; cur_run=[]
    for i,r in tr.iterrows():
        if r.pnl<=0:
            cur+=1; cur_run.append(r)
        else:
            consec_series.append(cur)
            if cur>max_consec:
                max_consec=cur; worst_run=list(cur_run)
            cur=0; cur_run=[]
    consec_series.append(cur)
    if cur>max_consec: max_consec=cur; worst_run=list(cur_run)
    print(f"    Longest losing streak: {max_consec} trades")
    if worst_run:
        run_pnl=sum(r.pnl for r in worst_run)
        run_start_eq=worst_run[0].equity_at_entry
        print(f"    Run total P&L: ${run_pnl:+.2f} from starting equity ${run_start_eq:.2f} = {run_pnl/run_start_eq*100:+.2f}%")
        print(f"    Run period: {worst_run[0].entry_time} → {worst_run[-1].exit_time}")
    # Distribution
    from collections import Counter
    streak_dist=Counter(consec_series)
    print(f"    Streak distribution (length: count): {dict(sorted(streak_dist.items()))}")
    print()

    # Worst 10-trade rolling window as % of starting equity
    print("  ── ROLLING 10-TRADE WORST WINDOW ──")
    tr_sorted=tr.sort_values('exit_time').reset_index(drop=True)
    tr_sorted['roll10_pnl']=tr_sorted.pnl.rolling(10).sum()
    # compute as % of equity at start of that window
    worst_roll_pnl=tr_sorted['roll10_pnl'].min()
    worst_roll_idx=tr_sorted['roll10_pnl'].idxmin()
    if pd.notna(worst_roll_idx):
        start_eq_roll=tr_sorted.loc[worst_roll_idx-9,'equity_at_entry']
        print(f"    Worst 10-trade window: ${worst_roll_pnl:+.2f} from equity ${start_eq_roll:.2f} = {worst_roll_pnl/start_eq_roll*100:+.2f}%")
        print(f"    Window: {tr_sorted.loc[worst_roll_idx-9,'entry_time']} → {tr_sorted.loc[worst_roll_idx,'exit_time']}")
    print()

    # Now: does $98 average loss mean $98 at $1k balance?
    print("  ── AVG LOSS DECOMPOSED BY ACCOUNT SIZE BUCKET ──")
    tr['eq_bucket']=pd.cut(tr['equity_at_entry'],
                           bins=[0,1100,2000,3000,5000,10000,50000],
                           labels=['$800-1.1k','$1.1-2k','$2-3k','$3-5k','$5-10k','$10k+'])
    print(f"    {'Bucket':12s} {'#Tr':>4} {'AvgLoss$':>10} {'AvgLoss%':>10} {'MaxLoss$':>10} {'MaxLoss%':>10}")
    for b in tr['eq_bucket'].cat.categories:
        sub=tr[(tr.eq_bucket==b)&(tr.pnl<=0)]
        if len(sub)==0: continue
        print(f"    {str(b):12s} {len(sub):4d} ${sub.pnl.mean():>9.2f} {sub.pnl_pct_equity.mean():>9.2f}% ${sub.pnl.min():>9.2f} {sub.pnl_pct_equity.min():>9.2f}%")
    print()

    # Q-start equity vs worst intra-Q DD
    print("  ── QUARTER START EQUITY AND WORST DD ──")
    for p in sorted(tr.period.unique()):
        sub=tr[tr.period==p]
        sub_eq=eq[eq.period==p]
        if len(sub_eq)==0: continue
        ps=sub_eq.mtm.iloc[0]
        tr_=sub_eq.mtm.min()
        dd=(ps-tr_)/ps*100 if tr_<ps else 0
        # avg loss size during that quarter
        l=sub[sub.pnl<=0]
        avg_l_pct=l.pnl_pct_equity.mean() if len(l) else 0
        print(f"    Q{int(p)+1}: start ${ps:,.2f}, worst DD {dd:.2f}%, avg loss {avg_l_pct:.2f}% of eq, {len(sub)} trades")

def mmc_pct_for_tier(t):
    return {1:3.2,3:1.6,2:0.0}.get(t,0)

if __name__=='__main__':
    main()
