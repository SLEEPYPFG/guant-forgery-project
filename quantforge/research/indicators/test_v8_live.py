from pathlib import Path
import sys,json,importlib.util,numpy as np,pandas as pd
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.strategy import atr,adx
from core.risk import RiskConfig
from core.engine import PaperBroker,ExecutionConfig
s=importlib.util.spec_from_file_location('a',ROOT/'research/indicators/test_m5v2_a.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
def build(df,news):
 o=df.copy();n=len(o);o['atr']=atr(o,14);o['adx']=adx(o,14);d=a.halftrend(o,2)
 tr=pd.concat([o.high-o.low,(o.high-o.close.shift()).abs(),(o.low-o.close.shift()).abs()],axis=1).max(axis=1);chop=100*np.log10(tr.rolling(14).sum()/(o.high.rolling(14).max()-o.low.rolling(14).min()).replace(0,np.nan))/np.log10(14);mov=o.high.rolling(15).max()-o.low.rolling(15).min()
 raw=np.zeros(n,dtype=int);pos=0;last=-9999;had_buy=had_sell=False
 for i in range(200,n):
  j=i-1
  if pos==1 and d[j]==1:pos=0
  elif pos==-1 and d[j]==0:pos=0
  q=pd.notna(o.adx.iloc[j]) and o.adx.iloc[j]>=15 and pd.notna(chop.iloc[j]) and chop.iloc[j]<58 and mov.iloc[j]>=9
  # V8 clock approximation, interpreted at execution bar i.
  minute=int(o.time.iloc[i].minute);hour=int(o.time.iloc[i].hour);blocked=news and (minute<15 or minute>55 or hour in (21,22))
  if pos==0 and i-last>=5 and q and not blocked:
   if d[j]==0 and not had_buy:raw[i]=1;pos=1;last=i;had_buy=True;had_sell=False
   elif d[j]==1 and not had_sell:raw[i]=-1;pos=-1;last=i;had_sell=True;had_buy=False
 o['raw_signal']=raw;o['exec_signal']=raw;return o
def run(name,x):
 risk=RiskConfig(initial_equity=10000,risk_pct=.005,max_drawdown_pct=.20,daily_loss_pct=.03,max_lots=2);ex=ExecutionConfig(spread=.30,slippage=.10,commission_per_lot=5,partial_fraction=.20,breakeven_r=1,trail_atr=1.5,max_bars=120)
 _,_,r=PaperBroker(risk,ex).run(x);r.update(name=name,signals=int((x.exec_signal!=0).sum()));return r
if __name__ == '__main__':
 df,m=load_ohlc(ROOT/'data/raw/GOLD m5.txt');out={'data':m,'method':'Causal entry reconstruction of V8 (HT2, ADX, CHOP, movement, one position/leg, cooldown). Uses canonical paper exits, not the Pine visual exit state; V8 Pine has no P&L accounting.','results':[run('V8 entries, no clock blackout',build(df,False)),run('V8 entries, clock blackout enabled',build(df,True))]};p=ROOT/'reports/indicator_audits/V8_LIVE_first_pass_results.json';p.write_text(json.dumps(out,indent=2,default=str));print(json.dumps(out,indent=2,default=str))
