"""Canonical V8 V1.2 candidate stream with broker-time normalization.

Raw LiteFinance export timestamps are server UTC+3. Output `time` is normalized
UTC. Quality is applied before the regime/state latch is fired, matching the
intended Pine/MT5 implementation policy.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from .strategy import atr,adx

def _halftrend(df:pd.DataFrame,amp:int=2)->np.ndarray:
 h,l,c=df.high.to_numpy(),df.low.to_numpy(),df.close.to_numpy();n=len(df);d=np.zeros(n,dtype=int);next_trend=0;max_low=l[0];min_high=h[0]
 hma=pd.Series(h).rolling(amp,min_periods=amp).mean().to_numpy();lma=pd.Series(l).rolling(amp,min_periods=amp).mean().to_numpy()
 for i in range(1,n):
  hi=np.max(h[max(0,i-amp+1):i+1]);lo=np.min(l[max(0,i-amp+1):i+1])
  if next_trend==1:
   max_low=max(lo,max_low)
   if not np.isnan(hma[i]) and hma[i]<max_low and c[i]<l[i-1]:d[i]=1;next_trend=0;min_high=h[i]
   else:d[i]=d[i-1]
  else:
   min_high=min(hi,min_high)
   if not np.isnan(lma[i]) and lma[i]>min_high and c[i]>h[i-1]:d[i]=0;next_trend=1;max_low=l[i]
   else:d[i]=d[i-1]
 return d

def build(df:pd.DataFrame,server_utc_offset_hours:int=3,clock_blackout:bool=True)->pd.DataFrame:
 o=df.copy();o['source_server_time']=o.time;o['time']=pd.to_datetime(o.time,utc=True)-pd.Timedelta(hours=server_utc_offset_hours)
 o['atr']=atr(o,14);o['adx']=adx(o,14);n=len(o);d=_halftrend(o,2)
 tr=pd.concat([o.high-o.low,(o.high-o.close.shift()).abs(),(o.low-o.close.shift()).abs()],axis=1).max(axis=1)
 den=(o.high.rolling(14).max()-o.low.rolling(14).min()).replace(0,np.nan);o['chop']=100*np.log10(tr.rolling(14).sum()/den)/np.log10(14)
 move=o.high.rolling(15).max()-o.low.rolling(15).min();ema=o.close.ewm(span=20,adjust=False).mean()
 raw=np.zeros(n,dtype=int);pos=0;had_buy=had_sell=False
 qscore=np.zeros(n);extension=np.full(n,np.nan)
 for i in range(200,n):
  j=i-1
  if pos==1 and d[j]==1:pos=0
  elif pos==-1 and d[j]==0:pos=0
  body=abs(o.close.iloc[j]-o.open.iloc[j])/o.atr.iloc[j];mov=move.iloc[j]/o.atr.iloc[j]
  score=(1 if o.adx.iloc[j]>=15 else 0)+(1 if o.adx.iloc[j]>=25 else 0)+(1 if o.chop.iloc[j]<60 else 0)+(1 if mov>=1 else 0)+(1 if body>=.25 else 0)
  ext=abs(o.close.iloc[j]-ema.iloc[j])/o.atr.iloc[j];qscore[i]=score;extension[i]=ext
  ts=o.time.iloc[i];blocked=clock_blackout and (ts.minute<15 or ts.minute>55 or ts.hour in (21,22))
  quality=o.adx.iloc[j]>=15 and o.chop.iloc[j]<58 and move.iloc[j]>=9 and score>=4 and ext<=1 and not blocked
  if pos==0 and quality:
   if d[j]==0 and not had_buy:raw[i]=1;pos=1;had_buy=True;had_sell=False
   elif d[j]==1 and not had_sell:raw[i]=-1;pos=-1;had_sell=True;had_buy=False
 o['halftrend_state']=d;o['quality_score']=qscore;o['ema_extension_atr']=extension;o['raw_signal']=raw;o['exec_signal']=raw
 return o
