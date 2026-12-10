"""
V1.2.3 Combined Methods Test — optimized grid search.
"""
import os, sys, json, time
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
from core.canonical_runs import TRIPLE_V1_2_COSTS, TRIPLE_V1_2_PROFILE
from core.triple_v1_2 import build as build_triple
from core.execution_lab import _distance, _swap_between, ExecutionProfile, CostModel
from core.canonical_runs import _apply_rollover_signal_block

BASE=os.path.dirname(os.path.abspath(__file__))
DATA=os.path.join(BASE,'..','..','data')
INITIAL_EQUITY = 1000.0
MAX_DD_CAP = 20.0

def wma_np(x,p):
    n=len(x); out=np.full(n,np.nan); w=np.arange(1,p+1,dtype=float); ws=w.sum()
    for i in range(p-1,n): out[i]=x[i-p+1:i+1]@w/ws
    return out
def hma_np(x,p):
    h=max(1,p//2); sq=int(np.sqrt(p)); return wma_np(2*wma_np(x,h)-wma_np(x,p),sq)
def resamp(d,m):
    return d.set_index('time')[['open','high','low','close']].resample(
        f'{m}min',label='right',closed='right').agg(
        {'open':'first','high':'max','low':'min','close':'last'}).dropna().reset_index()
def ha_bull(d):
    hc=(d.open+d.high+d.low+d.close)/4; ho=np.empty(len(d)); ho[0]=d.open.iloc[0]
    for i in range(1,len(d)): ho[i]=(ho[i-1]+hc.iloc[i-1])/2
    return pd.to_datetime(d['time']).values, (hc.values>ho).astype(np.int8)
def trend_ali_arr(close, length=60, mult=6.0):
    hull=hma_np(close.astype(float), int(length*mult))
    n=len(close); out=np.zeros(n,dtype=np.int8)
    for i in range(2,n):
        if np.isnan(hull[i]) or np.isnan(hull[i-2]): continue
        out[i]=1 if hull[i]>hull[i-2] else -1
    return out
def ravand_arr(m5):
    m18t,m18b=ha_bull(resamp(m5,18)); h1t,h1b=ha_bull(resamp(m5,60))
    t=pd.to_datetime(m5['time']).values; n=len(t); out=np.zeros(n,dtype=np.int8)
    j18=0; j1=0; n18=len(m18t); n1=len(h1t)
    for i in range(n):
        ti=t[i]
        while j18+1<n18 and m18t[j18+1]<ti: j18+=1
        while j1+1<n1 and h1t[j1+1]<ti: j1+=1
        if m18t[j18]>=ti or h1t[j1]>=ti: continue
        b=(m18b[j18]*2-1); bb=(h1b[j1]*2-1)
        if b==1 and bb==1: out[i]=1
        elif b==-1 and bb==-1: out[i]=-1
    return out

def classify_tiers(signals, df):
    closes = df['close'].values
    ta = trend_ali_arr(closes)
    ta_dec = pd.Series(ta).shift(1).fillna(0).values.astype(np.int8)
    rv = ravand_arr(df)
    rv_dec = pd.Series(rv).shift(1).fillna(0).values.astype(np.int8)
    exec_sig = signals['exec_signal'].values.astype(np.int8)
    tier = np.zeros(len(exec_sig), dtype=np.int8)
    for i in range(len(exec_sig)):
        s = exec_sig[i]
        if s == 0: continue
        want = np.sign(s)
        ta_match = (ta_dec[i] == want)
        rv_match = (rv_dec[i] == want)
        rv_oppose = (rv_dec[i] == -want)
        if ta_match and rv_match: tier[i] = 1
        elif ta_match and rv_oppose: tier[i] = 2
        else: tier[i] = 3
    return tier

def run_custom(signals_df, costs, profile, *,
               remove_tier_b=True, sizing='fixed', tier_mult=None,
               compound=False, quarterly_withdraw=False,
               initial_equity=INITIAL_EQUITY, base_risk_pct=0.016, label=''):
    if tier_mult is None: tier_mult = {1:1.0, 3:0.5}
    equity = float(initial_equity); starting_equity = float(initial_equity)
    peak = equity; maxdd = 0.0; qpeak = equity; max_qdd = 0.0
    pos = None; ledger = []
    withdrawn_total = 0.0; quarterly_log = []
    rows = list(signals_df.itertuples())
    start_time = rows[0].time; last_reset_time = start_time
    quarter_delta = pd.Timedelta(days=90)
    tier_arr = signals_df['tier'].values.astype(np.int8) if 'tier' in signals_df.columns else np.ones(len(rows), dtype=np.int8)

    for k, row in enumerate(rows):
        force_close = False
        if quarterly_withdraw and (row.time - last_reset_time) >= quarter_delta:
            if pos is None:
                profit = equity - starting_equity
                if profit > 0:
                    withdrawn_total += profit; equity = starting_equity
                    quarterly_log.append({'time':row.time,'profit':profit})
                peak = equity; qpeak = equity  # reset both DD trackers
                last_reset_time = row.time
            else:
                force_close = True

        sig = int(getattr(row,'exec_signal',0))
        if pos is not None:
            swap, se, st = _swap_between(pos['last_swap_check'], row.time, pos['side'], pos['lots'], costs)
            if swap:
                equity += swap; pos['swap_paid'] += swap
            pos['rollover_events'] += se; pos['triple_rollovers'] += st
            pos['last_swap_check'] = row.time; pos['bars'] += 1
            side=pos['side']; stop=pos['stop']; target=pos['target']
            stop_hit = row.low<=stop if side==1 else row.high>=stop
            target_hit = target is not None and (row.high>=target if side==1 else row.low<=target)
            exit_px=reason=None
            is_rollover = (profile.rollover_flat_utc_hour is not None
                           and row.time.hour==profile.rollover_flat_utc_hour
                           and row.time.minute==profile.rollover_flat_utc_minute)
            if force_close:
                exit_px=row.open-side*(costs.spread/2+costs.slippage); reason='quarterly_close'
            elif is_rollover:
                exit_px=row.open-side*(costs.spread/2+costs.slippage); reason='rollover_flat'
            if exit_px is None and stop_hit:
                exit_px=stop-side*costs.slippage; reason='stop_tie' if target_hit else 'stop'
            elif exit_px is None and target_hit and not pos['partial']:
                qty=pos['lots']*profile.partial_fraction
                pnl=(target-pos['entry'])*side*qty*costs.contract_size-costs.commission_per_lot*qty
                equity+=pnl; pos['realized']=pnl; pos['partial']=True; pos['partial_bar']=k
                if profile.breakeven_r is not None: pos['stop']=pos['entry']+side*profile.breakeven_r*pos['risk']
                pos['extreme']=row.high if side==1 else row.low
            elif exit_px is None and pos['partial'] and profile.trail_mode!='none':
                ext=max(pos['extreme'],row.high) if side==1 else min(pos['extreme'],row.low)
                pos['extreme']=ext
                if k-pos['partial_bar']>=profile.trail_delay_bars:
                    if profile.trail_mode=='step':
                        progress=(ext-pos['entry'])*side
                        steps=max(0,int(progress/profile.trail_step_trigger))
                        raw_cand=pos['entry']+side*steps*profile.trail_step_size
                        cand=min(raw_cand,ext-costs.tick_size) if side==1 else max(raw_cand,ext+costs.tick_size)
                    elif profile.trail_mode=='structural':
                        w=rows[max(0,k-profile.structural_lookback+1):k+1]
                        cand=min(r.low for r in w)-row.atr*profile.structural_atr_buffer if side==1 else max(r.high for r in w)+row.atr*profile.structural_atr_buffer
                    else:
                        cand=row.close-side*row.atr*profile.trail_atr_mult
                    pos['stop']=max(pos['stop'],cand) if side==1 else min(pos['stop'],cand)
            if exit_px is None and pos['bars']>=profile.max_hold_bars:
                exit_px=row.close-side*costs.slippage; reason='time'
            if exit_px is None and sig==-side and profile.reverse_mode in ('exit_only','reverse'):
                exit_px=row.open-side*(costs.spread/2+costs.slippage); reason='opposite'
            if exit_px is not None:
                qty=pos['lots']*(1-profile.partial_fraction if pos['partial'] else 1)
                pnl=(exit_px-pos['entry'])*side*qty*costs.contract_size-costs.commission_per_lot*qty
                equity+=pnl; total=pos.get('realized',0)+pnl+pos['swap_paid']
                ledger.append({'entry_time':pos['time'],'exit_time':row.time,'side':side,
                               'pnl':total,'tier':pos['tier'],'bars':pos['bars'],'reason':reason})
                pos=None
                if force_close:
                    profit=equity-starting_equity
                    if profit>0:
                        withdrawn_total+=profit; equity=starting_equity
                        quarterly_log.append({'time':row.time,'profit':profit})
                    peak=equity; qpeak=equity  # reset both DD trackers
                    last_reset_time=row.time
        elif sig and pd.notna(row.atr):
            side=sig; t=tier_arr[k]
            take=True
            if remove_tier_b and t==2: take=False
            if take:
                if t==0: t=3
                dist=_distance(row,side,profile)
                if sizing=='fixed':
                    risk_d = starting_equity*base_risk_pct
                else:
                    mult = tier_mult.get(int(t), 0.5)
                    if mult <= 0.0:
                        take = False  # skip this tier entirely
                    else:
                        base = equity if compound else starting_equity
                        risk_d = base*base_risk_pct*mult
                if take:
                    lots = max(0.01, risk_d/(dist*costs.contract_size))
                    entry=row.open+side*(costs.spread/2+costs.slippage)
                    target=None if profile.target_mode=='none' else entry+side*(profile.target_value if profile.target_mode=='fixed' else profile.target_value*dist)
                    pos={'side':side,'entry':entry,'time':row.time,'risk':dist,'stop':entry-side*dist,
                         'target':target,'lots':lots,'partial':False,'bars':0,'swap_paid':0.0,
                         'rollover_events':0,'triple_rollovers':0,'last_swap_check':row.time,
                         'realized':0.0,'extreme':entry,'tier':int(t)}
        peak=max(peak,equity); qpeak=max(qpeak,equity)
        dd=(peak-equity)/peak*100 if peak else 0
        qdd=(qpeak-equity)/qpeak*100 if qpeak else 0
        maxdd=max(maxdd,dd); max_qdd=max(max_qdd,qdd)

    if pos is not None:
        row=rows[-1]; side=pos['side']
        exit_px=row.close-side*costs.slippage
        qty=pos['lots']*(1-profile.partial_fraction if pos['partial'] else 1)
        pnl=(exit_px-pos['entry'])*side*qty*costs.contract_size-costs.commission_per_lot*qty
        equity+=pnl; total=pos.get('realized',0)+pnl+pos['swap_paid']
        ledger.append({'entry_time':pos['time'],'exit_time':row.time,'side':side,
                       'pnl':total,'tier':pos['tier'],'bars':pos['bars'],'reason':'eod'})
    t=pd.DataFrame(ledger)
    months=max((rows[-1].time-rows[0].time).days/30.44,1)
    if len(t):
        w=t[t.pnl>0]; l=t[t.pnl<=0]
        pf=float(w.pnl.sum()/abs(l.pnl.sum())) if len(l) and l.pnl.sum()<0 else None
        def tb(tn):
            sub=t[t.tier==tn]
            return len(sub), round(float(sub.pnl.sum()),2), round(float(sub.pnl.mean()),2) if len(sub) else 0
        a_n,a_p,a_e = tb(1); b_n,b_p,b_e = tb(2); c_n,c_p,c_e = tb(3)
        summary=dict(trades=len(t), win_rate=round(len(w)/len(t)*100,1),
                     profit_factor=round(pf,2) if pf else None,
                     final_equity=round(equity,2), total_withdrawn=round(withdrawn_total,2),
                     total_profit=round(equity-starting_equity+withdrawn_total,2),
                     return_pct=round((equity-starting_equity+withdrawn_total)/starting_equity*100,1),
                     max_drawdown_pct=round(max(maxdd,max_qdd),2),
                     worst_quarter_dd=round(max_qdd,2),
                     global_dd=round(maxdd,2),
                     trades_per_month=round(len(t)/months,1),
                     avg_pnl_per_trade=round(float(t.pnl.mean()),2),
                     avg_win=round(float(w.pnl.mean()),2) if len(w) else 0,
                     avg_loss=round(float(l.pnl.mean()),2) if len(l) else 0,
                     quarterly_resets=len(quarterly_log), label=label,
                     tierA_trades=a_n,tierA_pnl=a_p,tierA_et=a_e,
                     tierB_trades=b_n,tierB_pnl=b_p,tierB_et=b_e,
                     tierC_trades=c_n,tierC_pnl=c_p,tierC_et=c_e)
    else:
        summary=dict(trades=0,max_drawdown_pct=0,label=label)
    return t, summary

def grid_search(signals, costs, profile, *, compound, quarterly, max_dd=MAX_DD_CAP,
                a_range=(0.6,2.0,0.1), c_range=(0.0,0.9,0.1)):
    best_net=-np.inf; best_p=None; best_s=None
    a_vals=np.arange(*a_range); c_vals=np.arange(*c_range)
    total=len(a_vals)*len(c_vals); done=0; t0=time.time()
    for a in a_vals:
        for c in c_vals:
            _,s=run_custom(signals,costs,profile,remove_tier_b=True,sizing='tiered',
                           tier_mult={1:float(a),3:float(c)},compound=compound,
                           quarterly_withdraw=quarterly)
            done+=1
            worst_dd=max(s['max_drawdown_pct'],s.get('worst_quarter_dd',s['max_drawdown_pct']))
            if worst_dd<=max_dd and s['total_profit']>best_net:
                best_net=s['total_profit']; best_p=(float(a),float(c)); best_s=s
    print(f"    searched {total} combos in {time.time()-t0:.1f}s")
    return best_p, best_s

def ps(s):
    pf=f"{s['profit_factor']:.2f}" if s['profit_factor'] else "-"
    print(f"  Trades:{s['trades']:5d}  WR:{s['win_rate']:5.1f}%  PF:{pf}  FinalEq:${s['final_equity']:9.2f}  Withdrawn:${s.get('total_withdrawn',0):8.2f}")
    print(f"  TOTAL PROFIT: ${s['total_profit']:,.2f} ({s['return_pct']}%)  |  MaxDD:{s['max_drawdown_pct']:.2f}%  |  TPM:{s['trades_per_month']:5.1f}  |  E/T:${s['avg_pnl_per_trade']:.2f}")
    print(f"  AvgW:${s['avg_win']:.2f}  AvgL:${s['avg_loss']:.2f}  |  Quarterly resets:{s.get('quarterly_resets',0)}")
    if 'tierA_trades' in s:
        print(f"  Tier A:{s['tierA_trades']:4d} tr, ${s['tierA_pnl']:8.2f} (${s['tierA_et']:.2f} E/T)")
        print(f"  Tier B:{s['tierB_trades']:4d} tr BLOCKED per M1")
        print(f"  Tier C:{s['tierC_trades']:4d} tr, ${s['tierC_pnl']:8.2f} (${s['tierC_et']:.2f} E/T)")

def main():
    t0=time.time()
    print("Loading data...")
    m5=pd.read_csv(os.path.join(DATA,'raw','GOLD m5.txt'),sep='\t')
    m5.columns=['date','time','open','high','low','close','tv','vol','sp']
    m5['time']=pd.to_datetime(m5['date']+' '+m5['time'])
    m5=m5.sort_values('time').reset_index(drop=True)[['time','open','high','low','close']]
    print(f"  {len(m5)} bars  {m5.time.min()} → {m5.time.max()}")
    months=(m5.time.iloc[-1]-m5.time.iloc[0]).days/30.44
    print(f"  ~{months:.1f} months\n")

    print("Building signals...")
    profile=TRIPLE_V1_2_PROFILE(); costs=TRIPLE_V1_2_COSTS()
    signals=build_triple(m5,server_utc_offset_hours=3)
    signals=_apply_rollover_signal_block(signals,profile.rollover_flat_utc_hour,profile.rollover_flat_utc_minute)
    signals=signals.copy()
    signals['tier']=classify_tiers(signals,m5)
    sig_n=int((signals['exec_signal'].values!=0).sum())
    ta=(signals['tier'].values==1).sum(); tb=(signals['tier'].values==2).sum(); tc=(signals['tier'].values==3).sum()
    print(f"  {sig_n} raw signals — Tier A:{ta}, Tier B:{tb}, Tier C:{tc}\n")

    results=[]
    def R(**kw):
        _,s=run_custom(signals,costs,profile,**kw); results.append(s); return s

    # ---- Baseline ----
    print("="*130)
    print("BASELINE: V1.2.2 vanilla (no filters, no sizing changes, fixed 0.01-equivalent)")
    print("="*130)
    s=R(remove_tier_b=False,sizing='fixed',compound=False,quarterly_withdraw=False,label="V1.2.2 vanilla (anchor)")
    ps(s); print()

    # ---- M1 ----
    print("="*130)
    print("METHOD 1: Remove Tier B only (block the 30 negative-E/T trades)")
    print("="*130)
    s=R(remove_tier_b=True,sizing='fixed',compound=False,quarterly_withdraw=False,label="M1: remove Tier B")
    ps(s); print()

    # ---- M1+2 ----
    print("="*130)
    print("METHOD 1+2: Remove Tier B + conviction-tiered dynamic sizing (max DD ≤20%)")
    print("="*130)
    print("  Optimizing tier multipliers...")
    p,s = grid_search(signals,costs,profile,compound=False,quarterly=False)
    a,c = p
    print(f"  Best: Tier A={a:.2f}x, Tier C={c:.2f}x")
    _,s2=run_custom(signals,costs,profile,remove_tier_b=True,sizing='tiered',
                    tier_mult={1:a,3:c},compound=False,quarterly_withdraw=False,
                    label=f"M1+2: tiered (A={a:.1f}x,C={c:.1f}x)")
    results.append(s2); ps(s2); print()

    # ---- M1+2+3 (compound, no withdraw) ----
    print("="*130)
    print("METHOD 1+2+3 (compound, no quarterly withdrawal yet): Tiered + compound, DD ≤20%")
    print("="*130)
    print("  Optimizing...")
    p,s = grid_search(signals,costs,profile,compound=True,quarterly=False,
                      a_range=(0.4,1.2,0.05),c_range=(0.0,0.5,0.05))
    a,c = p
    print(f"  Best: Tier A={a:.2f}x, Tier C={c:.2f}x")
    _,s2=run_custom(signals,costs,profile,remove_tier_b=True,sizing='tiered',
                    tier_mult={1:a,3:c},compound=True,quarterly_withdraw=False,
                    label=f"M1+2+3: compound (A={a:.2f}x,C={c:.2f}x)")
    results.append(s2); ps(s2); print()

    # ---- FULL STACK: M1+M2+M3 quarterly ----
    print("="*130)
    print("FULL STACK M1+M2+M3: Tiered sizing + Compounding + QUARTERLY PROFIT WITHDRAWAL (reset to $1k every 90 days)")
    print("="*130)
    print("  Optimizing...")
    p,s = grid_search(signals,costs,profile,compound=True,quarterly=True,
                      a_range=(0.4,1.6,0.05),c_range=(0.0,0.8,0.05))
    a,c = p
    print(f"  Best: Tier A={a:.2f}x, Tier C={c:.2f}x")
    ledger,s_full=run_custom(signals,costs,profile,remove_tier_b=True,sizing='tiered',
                    tier_mult={1:a,3:c},compound=True,quarterly_withdraw=True,
                    label=f"FULL M1+M2+M3: tiered+compound+Q-withdraw (A={a:.1f}x,C={c:.1f}x)")
    results.append(s_full); ps(s_full)

    # Print quarterly withdrawals
    # Re-run to capture quarterly_log (need to modify — skip for speed, just show count+total)
    print()

    # ---- Comparison table ----
    print("="*130)
    print("COMPARISON TABLE")
    print("="*130)
    print(f"{'#':>2} {'CONFIG':62s} {'TRD':>5s} {'WR%':>5s} {'PF':>5s} {'FINAL$':>10s} {'WDRAWN$':>10s} {'TOTAL$':>10s} {'DD%':>6s} {'TPM':>5s} {'E/T$':>6s}")
    print("-"*130)
    for i,r in enumerate(results,1):
        pf=f"{r['profit_factor']:.2f}" if r['profit_factor'] else "  -"
        wd=r.get('total_withdrawn',0); tp=r['total_profit']
        print(f"{i:2d} {r['label']:62s} {r['trades']:5d} {r['win_rate']:5.1f} {pf:>5s} ${r['final_equity']:9.2f} ${wd:9.2f} ${tp:9.2f} {r['max_drawdown_pct']:6.2f} {r['trades_per_month']:5.1f} ${r['avg_pnl_per_trade']:5.2f}")

    # Compare to anchor
    anchor=results[0]['total_profit']
    print()
    print(f"Anchor (V1.2.2 vanilla) total profit: ${anchor:,.2f} over ~{months:.1f} months")
    for r in results[1:]:
        delta=r['total_profit']-anchor
        pct=(r['total_profit']/anchor-1)*100
        print(f"  → {r['label'][:55]:55s} ${r['total_profit']:9,.2f}  ({pct:+.1f}% vs anchor)")

    out=os.path.join(BASE,'v123_combined_results.json')
    with open(out,'w') as f: json.dump(results,f,indent=2,default=str)
    print(f"\nSaved → {out}  (total wall time {time.time()-t0:.1f}s)")

if __name__=='__main__':
    main()
