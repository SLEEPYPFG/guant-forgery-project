"""
V1.2.2 × session windows × SRB filter augmentation.
Uses the canonical parity-verified run_triple_v1_2 engine + execution_lab so
results are directly comparable to the LONGRUN anchor ($4,122 / 50.2% / PF 1.48).

We override only:
  - entry filtering (session mask + SRB filters as additional signal gates)
  - leave exits/costs/risk management FROZEN (runner/trail/72-bar/rollover/commission/slip)
"""
import os, sys, json, time
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
from core.canonical_runs import (run_triple_v1_2, TRIPLE_V1_2_COSTS, TRIPLE_V1_2_RISK,
                                 TRIPLE_V1_2_PROFILE)
from core.triple_v1_2 import build as build_triple
from core.execution_lab import run_execution_lab
from core.risk import RiskConfig

BASE=os.path.dirname(os.path.abspath(__file__))
DATA=os.path.join(BASE,'..','..','data')

SESSIONS={'24h':(0,24*60),'London':(10*60,19*60),'NewYork':(16*60,24*60),
          'Overlap':(16*60,19*60),'London_to_NY':(10*60,24*60)}

def wma_np(x,p):
    n=len(x); out=np.full(n,np.nan); w=np.arange(1,p+1,dtype=float); ws=w.sum()
    for i in range(p-1,n): out[i]=x[i-p+1:i+1]@w/ws
    return out
def hma_np(x,p):
    h=max(1,p//2); sq=int(np.sqrt(p)); return wma_np(2*wma_np(x,h)-wma_np(x,p),sq)
def ha_raw(c):
    d=c.copy(); hc=(d.open+d.high+d.low+d.close)/4; ho=np.empty(len(d)); ho[0]=d.open.iloc[0]
    for i in range(1,len(d)): ho[i]=(ho[i-1]+hc.iloc[i-1])/2
    d['open']=ho; d['close']=hc.values
    d['high']=np.maximum(d.high.values,np.maximum(ho,hc.values))
    d['low']=np.minimum(d.low.values,np.minimum(ho,hc.values))
    return d
def trend_ali_arr(close, length=60, mult=6.0):
    hull=hma_np(close.astype(float), int(length*mult))
    n=len(close); out=np.zeros(n,dtype=np.int8)
    for i in range(2,n):
        if np.isnan(hull[i]) or np.isnan(hull[i-2]): continue
        out[i]=1 if hull[i]>hull[i-2] else -1
    return out
def resamp(d,m):
    return d.set_index('time')[['open','high','low','close']].resample(
        f'{m}min',label='right',closed='right').agg(
        {'open':'first','high':'max','low':'min','close':'last'}).dropna().reset_index()
def ha_bull(d):
    hc=(d.open+d.high+d.low+d.close)/4; ho=np.empty(len(d)); ho[0]=d.open.iloc[0]
    for i in range(1,len(d)): ho[i]=(ho[i-1]+hc.iloc[i-1])/2
    return pd.to_datetime(d['time']).values, (hc.values>ho).astype(np.int8)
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
def chop_arr(m5, bars=10, min_rng=10.0):
    return ((pd.Series(m5['high'].values).rolling(bars).max()-
             pd.Series(m5['low'].values).rolling(bars).min())<min_rng).values
def sess_mask(t, sname):
    sh,eh=SESSIONS[sname]
    tt=pd.DatetimeIndex(pd.to_datetime(t)); m=tt.hour*60+tt.minute
    return (m>=sh)&(m<eh) if sh<eh else ((m>=sh)|(m<eh))

def run_filtered(df_raw, *, session='24h', use_ta=False, use_rav=False, use_chop=False,
                ha_candles=False, label='', initial_equity=1000.0):
    """Build V1.2.2 signals (optionally on HA-transformed candles), then zero out
    exec_signal bars that violate any of the SRB filter gates. Then run through
    the canonical execution lab."""
    costs=TRIPLE_V1_2_COSTS()
    risk=TRIPLE_V1_2_RISK(initial_equity)
    profile=TRIPLE_V1_2_PROFILE()

    # HA transform of raw OHLC if requested (signals built on HA prices)
    if ha_candles:
        df=ha_raw(df_raw[['time','open','high','low','close']].copy())
    else:
        df=df_raw[['time','open','high','low','close']].copy()

    # Build signals (causal, aligned to closed-bar decision)
    signals=build_triple(df, server_utc_offset_hours=3)
    # Apply rollover signal block (matches canonical)
    from core.canonical_runs import _apply_rollover_signal_block
    signals=_apply_rollover_signal_block(signals, profile.rollover_flat_utc_hour, profile.rollover_flat_utc_minute)

    # Filter 1: session window (on decision bar = signal bar time -1 bar, but signals
    # at bar i fire on the OPEN of bar i using closed bar i-1, so we gate on the
    # signal row's 'time' which is the entry bar open, converted to UTC by build())
    # signals['time'] is UTC. Convert back to server time (UTC+3) for session check.
    sig_time_utc=pd.to_datetime(signals['time'], utc=True)
    sig_time_srv=sig_time_utc.dt.tz_convert(None)+pd.Timedelta(hours=3) if sig_time_utc.dt.tz is not None else sig_time_utc+pd.Timedelta(hours=3)
    s_mask=sess_mask(sig_time_srv, session).values if hasattr(sess_mask(sig_time_srv, session), 'values') else np.asarray(sess_mask(sig_time_srv, session))

    # Filter 2-4: SRB filters computed on the BUILD input df (server-time-indexed)
    closes=df['close'].values
    if use_ta:
        ta=trend_ali_arr(closes)
        # decision is on the PREVIOUS bar relative to the signal row, so shift
        ta_dec=pd.Series(ta).shift(1).fillna(0).values
    else:
        ta_dec=None
    if use_rav:
        rv=ravand_arr(df)
        rv_dec=pd.Series(rv).shift(1).fillna(0).values
    else:
        rv_dec=None
    if use_chop:
        ch=chop_arr(df)
        ch_dec=pd.Series(ch).shift(1).fillna(True).values
    else:
        ch_dec=None

    exec_sig=signals['exec_signal'].values.copy()
    original_n=int((exec_sig!=0).sum())
    s_mask_arr=np.asarray(s_mask)
    for i in range(len(exec_sig)):
        if exec_sig[i]==0: continue
        want=np.sign(exec_sig[i])
        if not s_mask_arr[i]: exec_sig[i]=0; continue
        if ta_dec is not None and ta_dec[i]!=want and ta_dec[i]!=0: exec_sig[i]=0; continue
        if rv_dec is not None and rv_dec[i]!=want and rv_dec[i]!=0: exec_sig[i]=0; continue
        if ch_dec is not None and ch_dec[i]: exec_sig[i]=0; continue
    signals=signals.copy()
    signals['exec_signal']=exec_sig
    kept=int((exec_sig!=0).sum())

    ledger, summary = run_execution_lab(signals, profile, costs,
                                       initial_equity=risk.initial_equity,
                                       risk_pct=risk.risk_pct)
    # compute extra stats
    months=max((df.time.iloc[-1]-df.time.iloc[0]).days/30.44, 1)
    if len(ledger):
        w=ledger[ledger.pnl>0]; l=ledger[ledger.pnl<=0]
        eq=ledger.pnl.cumsum()+initial_equity
        mdd=((eq.cummax()-eq)/eq.cummax()).max()*100
        wr=len(w)/len(ledger)*100
        pf=float(w.pnl.sum()/abs(l.pnl.sum())) if len(l) and l.pnl.sum()<0 else None
        extra=dict(trades=len(ledger), wr=round(wr,1), pf=round(pf,2) if pf else None,
                   ret=round(summary['return_pct'],1), dd=round(mdd,2),
                   tpm=round(len(ledger)/months,1),
                   avg=round(ledger.pnl.mean(),2),
                   avg_w=round(w.pnl.mean(),2) if len(w) else 0,
                   avg_l=round(l.pnl.mean(),2) if len(l) else 0,
                   rdd=round(summary['return_pct']/mdd,2) if mdd>0 else None,
                   signals_kept=kept, signals_blocked=original_n-kept)
    else:
        extra=dict(trades=0, signals_kept=0, signals_blocked=original_n)
    return label, extra

def P(lab, r):
    if r['trades']==0:
        print(f"  {lab:<55} n=0   (signals kept={r['signals_kept']})"); return
    pf=f"{r['pf']:.2f}" if r['pf'] else "  ∞"
    rd=f"{r['rdd']:.2f}" if r['rdd'] else "  -"
    print(f"  {lab:<55} n={r['trades']:>4}  WR={r['wr']:>5.1f}%  PF={pf:>5}  "
          f"ret={r['ret']:>7.1f}%  DD={r['dd']:>5.2f}%  "
          f"TPM={r['tpm']:>5.1f}  E/T=${r['avg']:>6.2f}  "
          f"avW=${r['avg_w']:>6.2f} avL=${r['avg_l']:>6.2f}  R/DD={rd:>6}"
          f"   [sig:{r['signals_kept']}/{r['signals_kept']+r['signals_blocked']}]")

def main():
    print("Loading M5 (17 months)...")
    m5=pd.read_csv(os.path.join(DATA,'raw','GOLD m5.txt'), sep='\t')
    m5.columns=['date','time','open','high','low','close','tv','vol','sp']
    m5['time']=pd.to_datetime(m5['date']+' '+m5['time'])
    m5=m5.sort_values('time').reset_index(drop=True)[['time','open','high','low','close']]
    print(f"  {len(m5)} bars  {m5.time.min()} → {m5.time.max()}")
    print()

    results=[]
    def R(lab,res):
        results.append((lab,res)); P(lab,res)

    # Baseline: vanilla V1.2.2 24h using raw prices — should match LONGRUN
    print("="*135)
    print("CANONICAL BASELINE: vanilla V1.2.2 24h (should be close to LONGRUN: WR≈50%, PF≈1.48)")
    print("="*135)
    lab,res=run_filtered(m5, session='24h', label='V1.2.2 vanilla 24h (canonical)')
    R(lab,res)
    print()

    print("="*135)
    print("PART 1: SESSION-LIMITED entries (London/NY/Overlap/L→NY) on vanilla V1.2.2")
    print("="*135)
    for s in ['London','NewYork','Overlap','London_to_NY']:
        lab,res=run_filtered(m5, session=s, label=f'V1.2.2 {s} only')
        R(lab,res)
    print()

    print("="*135)
    print("PART 2: SRB filter ablations on 24h baseline (normal candles)")
    print("="*135)
    for lab,kw in [
        ('+ trend_ali (HMA L=360)',         dict(use_ta=True)),
        ('+ ravand (M18+H1 HA)',            dict(use_rav=True)),
        ('+ chop (10bar<$10 skip)',         dict(use_chop=True)),
        ('+ TA + RAV',                      dict(use_ta=True,use_rav=True)),
        ('+ TA + RAV + CHOP',               dict(use_ta=True,use_rav=True,use_chop=True)),
    ]:
        l,r=run_filtered(m5, session='24h', label='V1.2.2 24h '+lab, **kw); R(l,r)
    print()

    print("="*135)
    print("PART 3: Session windows stacked with best SRB filter combo (TA+RAV)")
    print("="*135)
    for s in ['London','NewYork','Overlap','London_to_NY']:
        l,r=run_filtered(m5, session=s, use_ta=True, use_rav=True, use_chop=True,
                         label=f'V1.2.2 {s} + TA+RAV+CHOP')
        R(l,r)
    print()

    print("="*135)
    print("PART 4: HA-candle signal build (build V1.2.2 on Heikin-Ashi), with sessions/filters")
    print("="*135)
    for lab,kw in [
        ('HA candles, 24h',                                  dict(ha_candles=True)),
        ('HA + TA+RAV+CHOP, 24h',                            dict(ha_candles=True,use_ta=True,use_rav=True,use_chop=True)),
        ('HA + TA+RAV+CHOP, London_to_NY',                   dict(ha_candles=True,session='London_to_NY',use_ta=True,use_rav=True,use_chop=True)),
        ('HA + TA+RAV+CHOP, NewYork',                        dict(ha_candles=True,session='NewYork',use_ta=True,use_rav=True,use_chop=True)),
        ('HA + TA+RAV+CHOP, London',                         dict(ha_candles=True,session='London',use_ta=True,use_rav=True,use_chop=True)),
        ('HA + TA+RAV+CHOP, Overlap',                        dict(ha_candles=True,session='Overlap',use_ta=True,use_rav=True,use_chop=True)),
    ]:
        l,r=run_filtered(m5, label='V1.2.2 '+lab, **kw); R(l,r)
    print()

    print("="*135)
    print("REFERENCE: LONGRUN parity anchor — WR 50.2%, PF 1.48, ret 412%, DD 10.1%, TPM 68, E/T $3.61")
    print("  (Run above uses $1k account, 1.6% risk, 0.01-equivalent lots per frozen spec.)")
    out=os.path.join(BASE,'v122_session_filter_results.json')
    with open(out,'w') as f: json.dump(results,f,indent=2,default=str)
    print(f"\nSaved → {out}")

if __name__=='__main__': main()
