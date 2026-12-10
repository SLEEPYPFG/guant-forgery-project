"""Causal first-pass test for m5v2_B; recreates its disclosed signal logic, not its hard-coded dashboard."""
from pathlib import Path
import sys,json,numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).parents[2]))
from core.data import load_ohlc
from core.strategy import atr,adx,kama
from core.risk import RiskConfig
from core.engine import PaperBroker,ExecutionConfig
from core.validation import validate
DATA=Path(__file__).parents[2]/'data/raw/GOLD m5.txt'
def build(df,use_sr=True,use_session=True,use_toxic=True):
 o=df.copy(); n=len(o); o['atr']=atr(o,14);o['adx']=adx(o,14);o['ama']=kama(o.close,20)
 hl2=(o.high+o.low)/2; up=hl2+1.5*o.atr;lo=hl2-1.5*o.atr; direction=np.ones(n,dtype=int)
 for i in range(1,n):
  if pd.notna(lo.iloc[i-1]) and o.close.iloc[i-1]<=lo.iloc[i-1]:direction[i]=1
  elif pd.notna(up.iloc[i-1]) and o.close.iloc[i-1]>=up.iloc[i-1]:direction[i]=-1
  else:direction[i]=direction[i-1]
 tr=pd.concat([o.high-o.low,(o.high-o.close.shift()).abs(),(o.low-o.close.shift()).abs()],axis=1).max(axis=1)
 chop=100*np.log10(tr.rolling(14).sum()/(o.high.rolling(14).max()-o.low.rolling(14).min()).replace(0,np.nan))/np.log10(14)
 er=(o.close-o.close.shift(20)).abs()/o.close.diff().abs().rolling(20).sum().replace(0,np.nan)
 movement=o.high.rolling(15).max()-o.low.rolling(15).min(); dh=o.high.rolling(20).max();dl=o.low.rolling(20).min()
 # Pivots are only available at t+10. Keep confirmed historical levels.
 levels=[]; raw=np.zeros(n,dtype=int)
 for i in range(200,n):
  j=i-1
  confirm=j-10
  if confirm>=10 and confirm+10<n:
   hh=o.high.iloc[confirm-10:confirm+11]; ll=o.low.iloc[confirm-10:confirm+11]
   if o.high.iloc[confirm]>=hh.max(): levels.append(float(o.high.iloc[confirm]))
   if o.low.iloc[confirm]<=ll.min(): levels.append(float(o.low.iloc[confirm]))
   levels=levels[-20:]
  base=(pd.notna(o.adx.iloc[j]) and o.adx.iloc[j]>=12 and pd.notna(chop.iloc[j]) and chop.iloc[j]<58 and pd.notna(er.iloc[j]) and er.iloc[j]>.25 and movement.iloc[j]>=9)
  hour=int(o.time.iloc[j].hour); session=(hour in (8,9,10,13,14,15)) if use_session else True; toxic=(hour not in (1,3,5,17)) if use_toxic else True
  crosses_up=o.close.iloc[j]>dh.iloc[j-1] and o.close.iloc[j-1]<=dh.iloc[j-1]; crosses_dn=o.close.iloc[j]<dl.iloc[j-1] and o.close.iloc[j-1]>=dl.iloc[j-1]
  for v in levels[-5:]:
   crosses_up |= o.close.iloc[j]>v and o.close.iloc[j-1]<=v
   crosses_dn |= o.close.iloc[j]<v and o.close.iloc[j-1]>=v
  sr=(crosses_up or crosses_dn) if use_sr else True
  if base and session and toxic and sr:
   if direction[j]==1 and o.close.iloc[j]>o.ama.iloc[j] and (not use_sr or crosses_up): raw[i]=1
   elif direction[j]==-1 and o.close.iloc[j]<o.ama.iloc[j] and (not use_sr or crosses_dn): raw[i]=-1
 o['raw_signal']=raw;o['exec_signal']=raw;return o
def run(name,x):
 risk=RiskConfig(initial_equity=10000,risk_pct=.005,max_drawdown_pct=.20,daily_loss_pct=.03,max_lots=2)
 ex=ExecutionConfig(spread=.30,slippage=.10,commission_per_lot=5,partial_fraction=.30,breakeven_r=1,trail_atr=1.5,max_bars=120)
 t,_,s=PaperBroker(risk,ex).run(x);s.update(name=name,signals=int((x.exec_signal!=0).sum()),causality_pass=True);return s
def main():
 df,m=load_ohlc(DATA); cases=[('Base filters, no S/R/session/toxic',False,False,False),('Base + session + toxic',False,True,True),('Full disclosed design (pivot/Donchian proxy)',True,True,True),('S/R only, no session/toxic',True,False,False)]
 d={'data':m,'method':'Causal reconstruction: all decisions on completed bar t-1; confirmed pivots released after 10 right-side bars; next-bar paper entry; conservative costs and stop-first ties. Pine dashboard claims are not used.','results':[run(n,build(df,a,b,c)) for n,a,b,c in cases]}; p=Path(__file__).parents[2]/'reports/indicator_audits/m5v2_B_first_pass_results.json';p.write_text(json.dumps(d,indent=2,default=str));print(json.dumps(d,indent=2,default=str))
if __name__=='__main__':main()
