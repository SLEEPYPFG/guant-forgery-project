from pathlib import Path
import sys,json,numpy as np,pandas as pd
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.strategy import atr,adx
from core.risk import RiskConfig
from core.engine import PaperBroker,ExecutionConfig
from core.entry_policy import EntryPolicy,apply_entry_policy

def signals(df):
 o=df.copy();n=len(o);o['atr']=atr(o,14);o['adx']=adx(o,14);ema=o.close.ewm(span=50,adjust=False).mean();basis=o.close.rolling(20).mean();dev=o.close.rolling(20).std();upper=basis+2*dev;lower=basis-2*dev
 tr=pd.concat([o.high-o.low,(o.high-o.close.shift()).abs(),(o.low-o.close.shift()).abs()],axis=1).max(axis=1);chop=100*np.log10(tr.rolling(14).sum()/(o.high.rolling(14).max()-o.low.rolling(14).min()).replace(0,np.nan))/np.log10(14);mov=o.high.rolling(15).max()-o.low.rolling(15).min()
 raw=np.zeros(n,dtype=int);pos=0;last=-9999;had_buy=had_sell=False
 # All conditions read at j=t-1, trade signal recorded at t.
 for i in range(200,n):
  j=i-1
  bull=o.close.iloc[j]>ema.iloc[j]; bear=o.close.iloc[j]<ema.iloc[j]
  near_low=o.close.iloc[j]<=lower.iloc[j]+(upper.iloc[j]-lower.iloc[j])*.2;near_high=o.close.iloc[j]>=upper.iloc[j]-(upper.iloc[j]-lower.iloc[j])*.2
  br_up=o.close.iloc[j]>upper.iloc[j] and o.close.iloc[j-1]<=upper.iloc[j-1];br_dn=o.close.iloc[j]<lower.iloc[j] and o.close.iloc[j-1]>=lower.iloc[j-1]
  if pos==1 and bear:pos=0;had_buy=False
  elif pos==-1 and bull:pos=0;had_sell=False
  q=pd.notna(o.adx.iloc[j]) and o.adx.iloc[j]>=15 and pd.notna(chop.iloc[j]) and chop.iloc[j]<58 and mov.iloc[j]>=9
  if pos==0 and i-last>=5 and q:
   if bull and (near_low or br_up) and not had_buy:raw[i]=1;pos=1;had_buy=True;last=i
   elif bear and (near_high or br_dn) and not had_sell:raw[i]=-1;pos=-1;had_sell=True;last=i
 o['raw_signal']=raw;o['exec_signal']=raw;return o

def score(name,x):
 risk=RiskConfig(initial_equity=10000,risk_pct=.005,max_drawdown_pct=.20,daily_loss_pct=.03,max_lots=2);ex=ExecutionConfig(spread=.30,slippage=.10,commission_per_lot=5,partial_fraction=.30,breakeven_r=1,trail_atr=1.5,max_bars=120)
 _,_,r=PaperBroker(risk,ex).run(x);r.update(policy=name,signals=int((x.exec_signal!=0).sum()));return r
df,m=load_ohlc(ROOT/'data/raw/GOLD m15.txt');x=signals(df);out={'data':m,'method':'BB(20,2)+EMA50 causal reconstruction. Conditions use completed bar, entry is next bar. Uses canonical paper exits because Pine does not implement its advertised order management.','results':[]}
for bars in (0,10,20):
 y=x.copy()
 if bars:y['exec_signal']=apply_entry_policy(y.exec_signal,policy=EntryPolicy(cooldown_bars=bars,allow_opposite_during_cooldown=True,one_position_at_a_time=True))
 out['results'].append(score('one_position_only' if not bars else f'{bars}-bar cooldown, symmetric opposite exception',y))
p=ROOT/'reports/indicator_audits/M15B_bollinger_first_pass_results.json';p.write_text(json.dumps(out,indent=2,default=str));print(json.dumps(out,indent=2,default=str))
