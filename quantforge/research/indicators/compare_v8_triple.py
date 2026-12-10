"""Apples-to-apples diagnostic for the locked V8 and Triple research candidates.

It deliberately compares signal streams only. It does NOT create a combined
strategy or sum their historical P&L: both trade the same XAUUSD risk budget and
must first pass overlap/concurrency and portfolio-risk work.
"""
from pathlib import Path
import importlib.util, json, sys
import numpy as np
import pandas as pd

ROOT=Path(__file__).parents[2]
sys.path.insert(0,str(ROOT))
from core.data import load_ohlc

def load_module(name, path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

def main():
    v8=load_module('qf_v8',ROOT/'research/indicators/test_v8_live.py')
    triple=load_module('qf_triple',ROOT/'research/indicators/test_triple_merged.py')
    df, meta=load_ohlc(ROOT/'data/raw/GOLD m5.txt')
    # Both builders create causal next-bar signal fields. V8's True selects its
    # documented clock-blackout approximation; Triple is chart-TF only.
    a=v8.build(df,True)[['time','exec_signal']].rename(columns={'exec_signal':'v8'})
    b=triple.build(df)[['time','exec_signal']].rename(columns={'exec_signal':'triple'})
    x=a.merge(b,on='time',how='inner')
    av=x.v8!=0; bt=x.triple!=0
    simultaneous=av & bt
    same=simultaneous & (x.v8==x.triple)
    opposite=simultaneous & (x.v8==-x.triple)
    # A short proximity window highlights practical duplicate-risk pressure.
    # Count each V8 signal with any Triple signal within +/- 72 M5 bars (6h).
    vi=np.flatnonzero(av.to_numpy()); ti=np.flatnonzero(bt.to_numpy())
    nearby=0
    if len(ti):
        for ix in vi:
            p=np.searchsorted(ti,ix)
            candidates=[]
            if p<len(ti): candidates.append(abs(ti[p]-ix))
            if p>0: candidates.append(abs(ti[p-1]-ix))
            nearby+=bool(candidates and min(candidates)<=72)
    active=x.loc[av|bt,['v8','triple']]
    corr=float(active.v8.corr(active.triple)) if len(active)>1 else None
    output={
      'purpose':'Signal-overlap diagnostic only; not a portfolio backtest.',
      'data':meta,
      'definitions':{
        'v8':'V8 causal HT2/ADX/CHOP/movement signal stream with documented clock blackout approximation.',
        'triple':'Chart-timeframe TIA EMA52 + dual HT + movement; MTF branch excluded.',
        'simultaneous':'Both streams emit at the exact same next-open decision timestamp.',
        'nearby':'A V8 decision has at least one Triple decision inside +/-72 M5 bars (6 hours).'
      },
      'signals':{
        'v8':int(av.sum()),'triple':int(bt.sum()),'union':int((av|bt).sum()),
        'simultaneous':int(simultaneous.sum()),'same_direction_simultaneous':int(same.sum()),
        'opposite_direction_simultaneous':int(opposite.sum()),
        'v8_share_simultaneous_pct':float(simultaneous.sum()/av.sum()*100) if av.sum() else 0,
        'triple_share_simultaneous_pct':float(simultaneous.sum()/bt.sum()*100) if bt.sum() else 0,
        'v8_signals_near_triple_6h':int(nearby),
        'v8_near_triple_6h_pct':float(nearby/len(vi)*100) if len(vi) else 0,
        'signed_signal_correlation_when_either_active':corr
      },
      'guardrail':'Do not run both profiles as independent full-risk systems on one XAUUSD account. They share market, time frame and trend-state ingredients. A joint ledger with one aggregate risk budget is required before any portfolio claim.'
    }
    out=ROOT/'reports/indicator_audits/V8_TRIPLE_signal_overlap.json'
    out.write_text(json.dumps(output,indent=2,default=str))
    print(json.dumps(output,indent=2,default=str))
if __name__=='__main__': main()
