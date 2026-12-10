from pathlib import Path
import sys,json,importlib.util,numpy as np,pandas as pd
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.strategy import atr,adx
from core.risk import RiskConfig
from core.engine import PaperBroker,ExecutionConfig
s=importlib.util.spec_from_file_location('a',ROOT/'research/indicators/test_m5v2_a.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
def h1_features(h1):
 x=h1.copy();x['atr']=atr(x,5);hl2=(x.high+x.low)/2;ub=hl2+.5*x.atr;lb=hl2-.5*x.atr;d=np.ones(len(x),dtype=int)
 for i in range(1,len(x)):
  if x.close.iloc[i-1]>ub.iloc[i-1]:d[i]=1
  elif x.close.iloc[i-1]<lb.iloc[i-1]:d[i]=-1
  else:d[i]=d[i-1]
 # TIA proxy: HA close/open, EMA40
 ha_c=(x.open+x.high+x.low+x.close)/4;ha_o=np.empty(len(x));ha_o[0]=(x.open.iloc[0]+x.close.iloc[0])/2
 for i in range(1,len(x)):ha_o[i]=(ha_o[i-1]+ha_c.iloc[i-1])/2
 x['msi']=d;x['macro']=np.where(x.close.rolling(10).mean()>x.close.rolling(50).mean(),1,-1);x['tia']=np.where(ha_c.ewm(span=40,adjust=False).mean()>pd.Series(ha_o).ewm(span=40,adjust=False).mean(),1,-1)
 return x[['time','msi','macro','tia']]
def build(m5,h1,mode):
 o=m5.copy();n=len(o);o['atr']=atr(o,14);o['adx']=adx(o,14);d=a.halftrend(o,2);tr=pd.concat([o.high-o.low,(o.high-o.close.shift()).abs(),(o.low-o.close.shift()).abs()],axis=1).max(axis=1);chop=100*np.log10(tr.rolling(14).sum()/(o.high.rolling(14).max()-o.low.rolling(14).min()).replace(0,np.nan))/np.log10(14);mov=o.high.rolling(15).max()-o.low.rolling(15).min()
 f=h1_features(h1).copy();f['available_at']=f.time+pd.Timedelta(hours=1);aligned=pd.merge_asof(o[['time']].sort_values('time'),f[['available_at','msi','macro','tia']].sort_values('available_at'),left_on='time',right_on='available_at',direction='backward')[['msi','macro','tia']].fillna(0)
 raw=np.zeros(n,dtype=int);pos=0;last=-9999;hb=hs=False
 for i in range(200,n):
  j=i-1
  if pos==1 and d[j]==1:pos=0
  elif pos==-1 and d[j]==0:pos=0
  q=pd.notna(o.adx.iloc[j]) and o.adx.iloc[j]>=18 and pd.notna(chop.iloc[j]) and chop.iloc[j]<58 and mov.iloc[j]>=10
  side=1 if d[j]==0 else -1
  gate=True
  if mode=='MSI':gate=aligned.msi.iloc[j]==side
  elif mode=='MACRO':gate=aligned.macro.iloc[j]==side
  elif mode=='TIA':gate=aligned.tia.iloc[j]==side
  elif mode=='ALL':gate=aligned.msi.iloc[j]==side and aligned.macro.iloc[j]==side and aligned.tia.iloc[j]==side
  if pos==0 and i-last>=3 and q and gate:
   if side==1 and not hb:raw[i]=1;pos=1;hb=True;hs=False;last=i
   elif side==-1 and not hs:raw[i]=-1;pos=-1;hs=True;hb=False;last=i
 o['raw_signal']=raw;o['exec_signal']=raw;return o
def score(name,x):
 risk=RiskConfig(initial_equity=10000,risk_pct=.005,max_drawdown_pct=.20,daily_loss_pct=.03,max_lots=2);ex=ExecutionConfig(spread=.30,slippage=.10,commission_per_lot=5,partial_fraction=.2,breakeven_r=1,trail_atr=1.5,max_bars=120);_,_,r=PaperBroker(risk,ex).run(x);r.update(component=name,signals=int((x.exec_signal!=0).sum()));return r
if __name__ == '__main__':
 m5,m=load_ohlc(ROOT/'data/raw/GOLD m5.txt');h1,_=load_ohlc(ROOT/'data/raw/GOLD h1.txt');out={'data':m,'method':'All H1 features map only after H1 close time (start timestamp + 1 hour). M5 decision at t-1 and paper entry at t. Canonical generic exit used; this is component ablation, not a reproduction of CHAMPION dashboard.','results':[]}
 for mode in ('BASE','MSI','MACRO','TIA','ALL'):out['results'].append(score(mode,build(m5,h1,mode)))
 p=ROOT/'reports/indicator_audits/CHAMPION_component_ablation.json';p.write_text(json.dumps(out,indent=2,default=str));print(json.dumps(out,indent=2,default=str))
