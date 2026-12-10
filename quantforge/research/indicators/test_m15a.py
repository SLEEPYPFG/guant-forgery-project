from pathlib import Path
import sys,json,importlib.util,numpy as np,pandas as pd
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.strategy import atr,adx
from core.risk import RiskConfig
from core.engine import PaperBroker,ExecutionConfig
# import tested HalfTrend reference
s=importlib.util.spec_from_file_location('a',ROOT/'research/indicators/test_m5v2_a.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
def build(df):
 o=df.copy();n=len(o);o['atr']=atr(o,14);o['adx']=adx(o,14);d=a.halftrend(o,4)
 tr=pd.concat([o.high-o.low,(o.high-o.close.shift()).abs(),(o.low-o.close.shift()).abs()],axis=1).max(axis=1)
 chop=100*np.log10(tr.rolling(14).sum()/(o.high.rolling(14).max()-o.low.rolling(14).min()).replace(0,np.nan))/np.log10(14);move=o.high.rolling(15).max()-o.low.rolling(15).min()
 raw=np.zeros(n,dtype=int);pos=0;last=-9999;had_buy=had_sell=False
 for i in range(200,n):
  j=i-1
  if pos==1 and d[j]==1:pos=0
  elif pos==-1 and d[j]==0:pos=0
  quality=pd.notna(o.adx.iloc[j]) and o.adx.iloc[j]>=15 and pd.notna(chop.iloc[j]) and chop.iloc[j]<58 and move.iloc[j]>=9
  if pos==0 and i-last>=8 and quality:
   if d[j]==0 and not had_buy: raw[i]=1;pos=1;last=i;had_buy=True;had_sell=False
   elif d[j]==1 and not had_sell: raw[i]=-1;pos=-1;last=i;had_sell=True;had_buy=False
 o['raw_signal']=raw;o['exec_signal']=raw;return o
df,m=load_ohlc(ROOT/'data/raw/GOLD m15.txt');x=build(df)
risk=RiskConfig(initial_equity=10000,risk_pct=.005,max_drawdown_pct=.20,daily_loss_pct=.03,max_lots=2);ex=ExecutionConfig(spread=.30,slippage=.10,commission_per_lot=5,partial_fraction=.30,breakeven_r=1,trail_atr=1.5,max_bars=120)
t,_,r=PaperBroker(risk,ex).run(x);r.update(signals=int((x.exec_signal!=0).sum()),data=m,method='Causal M15 signal reconstruction; entry on next bar; canonical ATR execution used because supplied Pine does not implement its SL/TP/trailing inputs.')
p=ROOT/'reports/indicator_audits/M15A_first_pass_results.json';p.write_text(json.dumps(r,indent=2,default=str));print(json.dumps(r,indent=2,default=str))
