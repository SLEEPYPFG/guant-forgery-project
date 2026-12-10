"""Classify MT5-only Triple candidate events against Python state gate.

Uses the user-provided broker backfill CSV and the supplied raw LiteFinance M5
history. Raw timestamps are normalized from server UTC+3 to UTC.
"""
from pathlib import Path
import sys,importlib.util,json
import numpy as np,pandas as pd
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.strategy import atr

def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def build_debug(df):
 a=load('halftrend_debug',ROOT/'research/indicators/test_m5v2_a.py')
 o=df.copy();o['atr']=atr(o,14);n=len(o);hao=np.empty(n);hac=(o.open+o.high+o.low+o.close).to_numpy()/4;hao[0]=(o.open.iloc[0]+o.close.iloc[0])/2
 for i in range(1,n):hao[i]=(hao[i-1]+hac[i-1])/2
 hah=np.maximum(o.high.to_numpy(),np.maximum(hao,hac));hal=np.minimum(o.low.to_numpy(),np.minimum(hao,hac))
 ma_o=pd.Series(hao).ewm(span=52,adjust=False).mean();ma_c=pd.Series(hac).ewm(span=52,adjust=False).mean();ma_h=pd.Series(hah).ewm(span=52,adjust=False).mean();ma_l=pd.Series(hal).ewm(span=52,adjust=False).mean();bull=(ma_c-ma_o)>0
 d1=a.halftrend(o,2);d2=a.halftrend(o,4);move=o.high.rolling(10).max()-o.low.rolling(10).min();hadb=hads=False;rows=[]
 for i in range(200,n):
  j=i-1;bodylo=min(o.open.iloc[j],o.close.iloc[j]);bodyhi=max(o.open.iloc[j],o.close.iloc[j]);extl=(bodylo-ma_h.iloc[j])/o.atr.iloc[j];exts=(ma_l.iloc[j]-bodyhi)/o.atr.iloc[j]
  if d1[j]!=0 or d2[j]!=0:hadb=False
  if d1[j]!=1 or d2[j]!=1:hads=False
  longq=d1[j]==0 and d2[j]==0 and bull.iloc[j] and bodylo>ma_c.iloc[j] and bodylo>ma_h.iloc[j] and move.iloc[j]>20 and extl<=1.5
  shortq=d1[j]==1 and d2[j]==1 and not bull.iloc[j] and bodyhi<ma_c.iloc[j] and bodyhi<ma_l.iloc[j] and move.iloc[j]>20 and exts<=1.5
  before_long,before_short=hadb,hads;emitted='NONE';reason='no_quality'
  if longq and not hadb: emitted='LONG';hadb=True;reason='emitted'
  elif shortq and not hads: emitted='SHORT';hads=True;reason='emitted'
  elif longq and hadb: reason='long_state_already_fired'
  elif shortq and hads: reason='short_state_already_fired'
  rows.append({'time_raw_server':o.time.iloc[i],'time_utc':o.time.iloc[i]-pd.Timedelta(hours=3),'python_emitted':emitted,'python_reason':reason,'d_fast':int(d1[j]),'d_slow':int(d2[j]),'tia_bull':bool(bull.iloc[j]),'long_quality':bool(longq),'short_quality':bool(shortq),'had_long_before':bool(before_long),'had_short_before':bool(before_short),'long_extension':float(extl),'short_extension':float(exts)})
 return pd.DataFrame(rows)
def main(mt5_path):
 mt5=pd.read_csv(mt5_path);mt5['time_utc']=pd.to_datetime(mt5.entry_eligible_utc_open,format='%Y.%m.%d %H:%M',utc=True)
 df,_=load_ohlc(ROOT/'data/raw/XAUUSD_o_M5_202606010105_202607211355.csv');py=build_debug(df)
 allx=mt5.merge(py,on='time_utc',how='left');extras=allx[allx.python_emitted.isna() | (allx.direction!=allx.python_emitted)].copy()
 # For direct matched emissions do not show; compact export is only unmatched MT5 candidates.
 cols=['time_utc','direction','tia_extension_atr','body_atr','movement_atr','python_emitted','python_reason','d_fast','d_slow','tia_bull','long_quality','short_quality','had_long_before','had_short_before','long_extension','short_extension']
 extras[cols].to_csv(ROOT/'reports/indicator_audits/TRIPLE_MT5_ONLY_STATE_DEBUG.csv',index=False)
 counts=extras.python_reason.fillna('out_of_python_raw_range').value_counts().to_dict()
 out={'mt5_events':len(mt5),'mt5_only_events':len(extras),'classification_counts':counts,'status':'PYTHON_STATE_DEBUG_COMPLETE'}
 (ROOT/'reports/indicator_audits/TRIPLE_MT5_ONLY_STATE_DEBUG.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('usage: debug... /path/to/mt5.csv')
 main(sys.argv[1])
