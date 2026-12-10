"""Canonical Triple SR V1.2 broker-normalized candidate stream.

Quality is applied BEFORE the aligned-state gate is marked fired. This matches
validated Pine/MT5 behavior. Input export timestamps are LiteFinance server
UTC+3 and are normalized to UTC for execution/session accounting.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from .strategy import atr

def _halftrend(df:pd.DataFrame, amp:int)->np.ndarray:
    h,l,c=df.high.to_numpy(),df.low.to_numpy(),df.close.to_numpy();n=len(df)
    direction=np.zeros(n,dtype=int);next_trend=0;max_low=l[0];min_high=h[0]
    hma=pd.Series(h).rolling(amp,min_periods=amp).mean().to_numpy();lma=pd.Series(l).rolling(amp,min_periods=amp).mean().to_numpy()
    for i in range(1,n):
        hi=np.max(h[max(0,i-amp+1):i+1]);lo=np.min(l[max(0,i-amp+1):i+1])
        if next_trend==1:
            max_low=max(lo,max_low)
            if not np.isnan(hma[i]) and hma[i]<max_low and c[i]<l[i-1]: direction[i]=1;next_trend=0;min_high=h[i]
            else:direction[i]=direction[i-1]
        else:
            min_high=min(hi,min_high)
            if not np.isnan(lma[i]) and lma[i]>min_high and c[i]>h[i-1]: direction[i]=0;next_trend=1;max_low=l[i]
            else:direction[i]=direction[i-1]
    return direction

def build(df:pd.DataFrame, max_extension_atr:float=1.5, server_utc_offset_hours:int=3)->pd.DataFrame:
    """Return causal entry-eligible signals and trace features in true UTC."""
    o=df.copy()
    o['source_server_time']=o.time
    o['time']=pd.to_datetime(o.time,utc=True)-pd.Timedelta(hours=server_utc_offset_hours)
    o['atr']=atr(o,14);n=len(o)
    hao=np.empty(n);hac=(o.open+o.high+o.low+o.close).to_numpy()/4;hao[0]=(o.open.iloc[0]+o.close.iloc[0])/2
    for i in range(1,n):hao[i]=(hao[i-1]+hac[i-1])/2
    hah=np.maximum(o.high.to_numpy(),np.maximum(hao,hac));hal=np.minimum(o.low.to_numpy(),np.minimum(hao,hac))
    ma_o=pd.Series(hao,index=o.index).ewm(span=52,adjust=False).mean();ma_c=pd.Series(hac,index=o.index).ewm(span=52,adjust=False).mean();ma_h=pd.Series(hah,index=o.index).ewm(span=52,adjust=False).mean();ma_l=pd.Series(hal,index=o.index).ewm(span=52,adjust=False).mean();bull=ma_c>ma_o
    d1=_halftrend(o,2);d2=_halftrend(o,4);move=o.high.rolling(10).max()-o.low.rolling(10).min()
    raw=np.zeros(n,dtype=int);had_long=had_short=False
    ext=np.full(n,np.nan);body=np.full(n,np.nan);mov=np.full(n,np.nan)
    for i in range(200,n):
        j=i-1;bodylo=min(o.open.iloc[j],o.close.iloc[j]);bodyhi=max(o.open.iloc[j],o.close.iloc[j])
        if d1[j]!=0 or d2[j]!=0:had_long=False
        if d1[j]!=1 or d2[j]!=1:had_short=False
        lext=(bodylo-ma_h.iloc[j])/o.atr.iloc[j];sext=(ma_l.iloc[j]-bodyhi)/o.atr.iloc[j]
        longq=d1[j]==0 and d2[j]==0 and bull.iloc[j] and bodylo>ma_c.iloc[j] and bodylo>ma_h.iloc[j] and move.iloc[j]>20 and lext<=max_extension_atr
        shortq=d1[j]==1 and d2[j]==1 and not bull.iloc[j] and bodyhi<ma_c.iloc[j] and bodyhi<ma_l.iloc[j] and move.iloc[j]>20 and sext<=max_extension_atr
        if longq and not had_long:raw[i]=1;had_long=True;ext[i]=lext
        elif shortq and not had_short:raw[i]=-1;had_short=True;ext[i]=sext
        if raw[i]:body[i]=abs(o.close.iloc[j]-o.open.iloc[j])/o.atr.iloc[j];mov[i]=move.iloc[j]/o.atr.iloc[j]
    o['d_fast']=d1;o['d_slow']=d2;o['tia_bull']=bull;o['native_extension_atr']=ext;o['native_body_atr']=body;o['native_movement_atr']=mov;o['raw_signal']=raw;o['exec_signal']=raw
    return o
