"""
Monthly (30-day) variant of the 75/25 withdrawal rule — clean version.
At the end of each 30-day period:
  - close any open position at current bar open (worst-case liquidity assumption)
  - if period profit > 0: WD 75%, retain 25% -> next period starts at start + 25%*profit
  - if period profit <= 0: no WD, loss stays -> next period starts at current cash
Circuit breaker: stop if balance < $800.
"""
import os, sys, time
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
from core.canonical_runs import (TRIPLE_V1_2_COSTS, TRIPLE_V1_2_PROFILE,
                                 _apply_rollover_signal_block)
from core.triple_v1_2 import build as build_triple
from core.execution_lab import _swap_between
from research.srb.v123_combined_test import classify_tiers

BASE=os.path.dirname(os.path.abspath(__file__))
DATA=os.path.join(BASE,'..','..','data')
INITIAL=1000.0; CB=800.0; BASE_RISK=0.016; PDAYS=30

def _dist(row,side,prof):
    if prof.stop_mode=="atr":
        raw=row.atr*prof.stop_value
        return float(np.clip(raw,prof.stop_atr_floor,prof.stop_atr_ceiling))
    return prof.stop_value

def run(signals,costs,profile,tier_mult=None,remove_tier_b=True,period_days=PDAYS):
    cash=float(INITIAL); pos=None
    ledger=[]; wds=[]; eq=[]
    rows=list(signals.itertuples())
    ta=signals['tier'].values.astype(np.int8) if 'tier' in signals.columns else np.ones(len(rows),dtype=np.int8)
    pf=profile.partial_fraction
    t0=rows[0].time
    pst=t0             # current period start time
    psb=cash           # period start balance
    p_peak=cash        # period peak MTM equity
    p_mdd=0.0          # period max DD (running peak->trough)
    pi=0               # current period index
    stopped=False
    for k,row in enumerate(rows):
        if stopped: break
        bt=row.time
        days=(bt-t0).total_seconds()/86400
        dp=(bt-pst).total_seconds()/86400
        # ---- period boundary ----
        if dp>=period_days:
            # close any open position at this bar
            if pos is not None:
                s=pos['side']
                ex=row.open - s*(costs.spread/2+costs.slippage)
                q=pos['lots']*(1-pf if pos.get('part') else 1)
                p=(ex-pos['entry'])*s*q*costs.contract_size - costs.commission_per_lot*q
                cash+=p
                tot=pos.get('rp',0)+p+pos.get('swp',0)
                ledger.append({'entry_time':pos['t'],'exit_time':bt,'side':s,'pnl':tot,
                               'tier':pos['tier'],'bars':pos['bars'],'reason':'period','p':pi})
                pos=None
            # compute period P&L
            pp_=cash-psb
            if pp_>0:
                w=0.75*pp_; r=0.25*pp_
                cash=psb+r
            else:
                w=0.0; r=0.0
            hit_cb=cash<CB
            wds.append({'p':pi,'time':bt,'days':days,'start':psb,'pre_wd':psb+pp_,
                        'profit':pp_,'wd':w,'ret':r,'next':cash,'pmdd':p_mdd,'cb':hit_cb})
            # advance to next period
            pi+=1
            psb=cash; pst=bt; p_peak=cash; p_mdd=0.0
            if hit_cb: stopped=True; continue
        # ---- position management ----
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
            if ir: ex=row.open-side*(costs.spread/2+costs.slippage); rsn='roll'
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
                ex=row.open-side*(costs.spread/2+costs.slippage); rsn='opp'
            if ex is not None:
                q=pos['lots']*(1-pf if pos.get('part') else 1)
                p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
                cash+=p; tot=pos.get('rp',0)+p+pos.get('swp',0)
                ledger.append({'entry_time':pos['t'],'exit_time':bt,'side':side,'pnl':tot,
                               'tier':pos['tier'],'bars':pos['bars'],'reason':rsn,'p':pi})
                pos=None
        elif sig and pd.notna(row.atr):
            side=sig; t=int(ta[k]); take=not(remove_tier_b and t==2)
            if take:
                if t==0: t=3
                dist=_dist(row,side,profile)
                mult=1.0 if tier_mult is None else tier_mult.get(t,1.0)
                if mult>0:
                    rd=cash*BASE_RISK*mult
                    lots=max(0.01,rd/(dist*costs.contract_size))
                    entry=row.open+side*(costs.spread/2+costs.slippage)
                    tgt=None if profile.target_mode=='none' else entry+side*(
                        profile.target_value if profile.target_mode=='fixed' else profile.target_value*dist)
                    pos={'side':side,'entry':entry,'t':bt,'risk':dist,
                         'stop':entry-side*dist,'target':tgt,'lots':lots,'part':False,
                         'bars':0,'swp':0.0,'rp':0.0,'lsc':bt,'pb':0,'ext':entry,'tier':t}
        # ---- MTM & DD tracking ----
        if pos is None: mtm=cash
        else:
            qty=pos['lots']*(1-pf if pos.get('part') else 1)
            mtm=cash+(row.close-pos['entry'])*pos['side']*qty*costs.contract_size
        p_peak=max(p_peak,mtm)
        if p_peak>0: p_mdd=max(p_mdd,(p_peak-mtm)/p_peak*100)
        eq.append({'time':bt,'days':days,'cash':cash,'mtm':mtm,'pi':pi})
    # ---- close any open at end of data ----
    if pos is not None:
        row=rows[-1]; bt=row.time; days=(bt-t0).total_seconds()/86400
        side=pos['side']; ex=row.close-side*costs.slippage
        q=pos['lots']*(1-pf if pos.get('part') else 1)
        p=(ex-pos['entry'])*side*q*costs.contract_size-costs.commission_per_lot*q
        cash+=p; tot=pos.get('rp',0)+p+pos.get('swp',0)
        ledger.append({'entry_time':pos['t'],'exit_time':bt,'side':side,'pnl':tot,
                       'tier':pos['tier'],'bars':pos['bars'],'reason':'eod','p':pi})
        # final mtm
        mtm=cash
        p_peak=max(p_peak,mtm)
        if p_peak>0: p_mdd=max(p_mdd,(p_peak-mtm)/p_peak*100)
        eq.append({'time':bt,'days':days,'cash':cash,'mtm':mtm,'pi':pi})
    tr=pd.DataFrame(ledger); w=pd.DataFrame(wds); eq=pd.DataFrame(eq)
    return tr,w,eq,cash,stopped


def fmt(d): return f"d{d:.1f}"

def main():
    t0=time.time()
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
    t0s=signals['time'].iloc[0]; td=(signals['time'].iloc[-1]-t0s).total_seconds()/86400
    print(f"  Span: {td:.1f} days = {td/30.44:.2f} months\n")

    configs=[
        ("V1.2.2 vanilla (1.6% fixed, no filters, 75/25 MONTHLY WD)", None, False),
        ("V1.2.3 Conservative (A=1.5×, B blocked, C=0.8×, compounding, 75/25 MONTHLY)", {1:1.5,3:0.8}, True),
        ("V1.2.3 Full Stack (A=2.0×, B blocked, C=1.0×, compounding, 75/25 MONTHLY)", {1:2.0,3:1.0}, True),
    ]
    summary=[]
    for name,tm,rtb in configs:
        tr,w,eq,fc,st=run(signals,costs,profile,tier_mult=tm,remove_tier_b=rtb,period_days=PDAYS)
        tw=float(w['wd'].sum()) if len(w) else 0.0
        tp=tw+fc-INITIAL
        months=td/30.44
        wn=tr[tr.pnl>0]; ls=tr[tr.pnl<=0]
        wr=len(wn)/len(tr)*100 if len(tr) else 0
        pf=float(wn.pnl.sum()/abs(ls.pnl.sum())) if len(ls) and ls.pnl.sum()<0 else float('nan')
        # Build period starts from wds: period i starts at INITIAL if i=0, else w['next'][i-1]
        p_starts=[INITIAL]
        for i in range(len(w)): p_starts.append(float(w.iloc[i]['next']))
        # realized DD per period
        dd_list=[]; ipk_list=[]
        n_periods=len(p_starts)
        for pi in range(n_periods):
            sub=eq[eq['pi']==pi]
            if len(sub)==0:
                dd_list.append(0.0); ipk_list.append(0.0); continue
            ps=p_starts[pi]
            tr_=sub['mtm'].min()
            dd=(ps-tr_)/ps*100 if tr_<ps else 0
            dd_list.append(dd)
            rpk=sub['mtm'].cummax()
            ipk=float(((rpk-sub['mtm'])/rpk*100).max())
            ipk_list.append(ipk)
        print("="*140)
        print(f"# {name}")
        print(f"# Trades: {len(tr)}  WR: {wr:.1f}%  PF: {pf:.2f}  Withdrawn: ${tw:,.2f}  Final bal: ${fc:,.2f}")
        print(f"# TOTAL NET PROFIT: ${tp:,.2f}  ({tp/INITIAL*100:,.0f}% on $1k)")
        if st: print(f"# ⛔ CIRCUIT BREAKER HIT")
        print("="*140)
        print(f"\n  {'M':>2} {'Day range':13s} {'Start$':>9} {'End pre-WD':>10} {'Profit$':>10} {'WD 75%':>9} {'Retain':>9} {'Next M$':>9} {'DD vs start':>12} {'MTM pk-tr':>10} {'#Tr':>4}")
        print("  "+"-"*115)
        total_check=0.0
        for _,r in w.iterrows():
            p=int(r['p']); ps=p_starts[p]
            ipk=ipk_list[p]; dds=dd_list[p]
            n=int((tr['p']==p).sum())
            cb=" ⛔CB" if r['cb'] else ""
            d_s = 0.0 if p==0 else float(w.iloc[p-1]['days'])
            print(f"  {p+1:2d} {fmt(d_s):>5}-{fmt(r['days']):<5} ${ps:8.2f} ${r['pre_wd']:9.2f} ${r['profit']:+9.2f} ${r['wd']:8.2f} ${r['ret']:8.2f} ${r['next']:8.2f} {dds:11.2f}% {ipk:9.2f}% {n:4d}{cb}")
            total_check+=r['profit']
        # final partial period
        fp_p=len(w)
        fp=eq[eq['pi']==fp_p]
        if len(fp):
            ps=p_starts[fp_p]
            epre=fc; pfp=fc-ps
            tr_=fp['mtm'].min(); dds=(ps-tr_)/ps*100 if tr_<ps else 0
            rpk=fp['mtm'].cummax(); ipk=float(((rpk-fp['mtm'])/rpk*100).max())
            n=int((tr['p']==fp_p).sum())
            d_s=float(w.iloc[-1]['days']) if len(w) else 0
            print(f"  {fp_p+1:2d} {fmt(d_s):>5}-{fmt(td):<5} ${ps:8.2f} ${epre:9.2f} ${pfp:+9.2f} ${'0.00':>9s} ${'0.00':>9s} ${epre:8.2f} {dds:11.2f}% {ipk:9.2f}% {n:4d} (PARTIAL)")
            total_check+=pfp
        print()
        # chain
        ok=True
        for _,r in w.iterrows():
            p=int(r['p']); ps=p_starts[p]
            exp=ps+(0.25*r['profit'] if r['profit']>0 else r['profit'])
            if abs(exp-r['next'])>0.05:
                print(f"  ⚠ Chain break M{p+1}: start ${ps:.2f} profit ${r['profit']:.2f} → expect next ${exp:.2f}, got ${r['next']:.2f}")
                ok=False
        print(f"  Chain check: {'✅ intact' if ok else '❌ BROKEN'}")
        print(f"  Worst realized DD vs month start : {max(dd_list):.2f}%")
        print(f"  Worst intra-month MTM pk-tr       : {max(ipk_list):.2f}%")
        print(f"  Avg monthly net profit            : ${tp/months:,.2f}  ({(1+tp/INITIAL)**(1/months)-1:.1%} compounded/mo avg)")
        print(f"  Total cross-check                 : ${tp:,.2f} vs sum of month P&L ${total_check:,.2f}")
        print(f"  Gates:  ≥$100/mo (≥10%): {'✅' if tp/months>=100 else '❌'}    DD≤20%: {'✅' if max(dd_list)<=20 else '❌'}")
        print()
        summary.append({'name':name,'trades':len(tr),'wr':wr,'pf':pf,'tw':tw,'fc':fc,
                        'tp':tp,'worst_dd':max(dd_list),'worst_ipk':max(ipk_list),
                        'avg_mo':tp/months,'stopped':st})
    # ---- head-to-head ----
    print("="*140)
    print("# HEAD-TO-HEAD SUMMARY — Monthly (30-day) 75/25 WD")
    print("="*140)
    print()
    print(f"  {'Config':70s} {'Total$':>10} {'Bank$':>10} {'Final$':>10} {'Worst DD':>9} {'Avg/Mo$':>9} {'PF':>5} {'WR%':>5}")
    print("  "+"-"*130)
    for s in summary:
        print(f"  {s['name']:70s} ${s['tp']:9,.0f} ${s['tw']:9,.0f} ${s['fc']:9,.0f} {s['worst_dd']:8.2f}% ${s['avg_mo']:8,.0f} {s['pf']:5.2f} {s['wr']:5.1f}")
    print()
    print(f"Done in {time.time()-t0:.0f}s")

if __name__=='__main__':
    main()
