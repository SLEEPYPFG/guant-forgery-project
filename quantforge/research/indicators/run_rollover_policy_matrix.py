"""Broker-calibrated rollover-policy test, applied equally to V8 and Triple.

Compares only execution handling: accrue actual XAUUSD_o point-mode swap versus
flat at 20:55 UTC (five minutes before server-midnight 21:00 UTC). Signal,
stop, trail, quantity and 72-bar cap remain fixed.
"""
from pathlib import Path
import sys,importlib.util,json
import numpy as np,pandas as pd
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.execution_lab import ExecutionProfile,run_execution_lab
from core.litefinance_mock import LiteFinanceMockProfile
from core.entry_quality import score_completed_bar

def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def build_streams(df):
 v=load('v_roll',ROOT/'research/indicators/test_v8_live.py').build(df,True)
 tr=pd.concat([v.high-v.low,(v.high-v.close.shift()).abs(),(v.low-v.close.shift()).abs()],axis=1).max(axis=1);den=v.high.rolling(14).max()-v.low.rolling(14).min();v['chop']=100*np.log10(tr.rolling(14).sum()/den.replace(0,np.nan))/np.log10(14)
 q=score_completed_bar(v).quality_score;ema=v.close.ewm(span=20,adjust=False).mean();keep=(q.shift(1)>=4)&(((v.close-ema).abs()/v.atr).shift(1)<=1);v.loc[~keep,'exec_signal']=0
 p=load('t_roll',ROOT/'research/indicators/run_triple_full_protocol.py');t=p.filtered(p.enriched_triple(df),'extension_1_5atr')
 return {'V8_quality_single_runner':v,'TRIPLE_extension_single_runner':t}
def profile(name,flat):
 return ExecutionProfile(name=name,stop_mode='fixed',stop_value=16,target_mode='fixed',target_value=16,partial_fraction=0,partial_target_r=1,breakeven_r=1/16,trail_mode='step',trail_delay_bars=5,trail_step_trigger=3,trail_step_size=4,max_hold_bars=72,reverse_mode='ignore',rollover_flat_utc_hour=20 if flat else None,rollover_flat_utc_minute=55)
def run(x,name,flat):
 # A decision that becomes eligible exactly at 20:55 UTC would enter after the
 # forced flatten and cross the 21:00 rollover. Block that one entry boundary.
 z=x.copy()
 if flat:
  z.loc[(z.time.dt.hour==20)&(z.time.dt.minute==55),'exec_signal']=0
 l,r=run_execution_lab(z,profile(name,flat),LiteFinanceMockProfile().costs(),initial_equity=1000,risk_pct=.016)
 days=max((x.time.iloc[-1]-x.time.iloc[0]).total_seconds()/86400,1);r['monthly_net_pct']=r['return_pct']/(days/30.4375);r['tpm']=r['trades']/(days/30.4375);r['rollover_flat_exits']=int((l.reason=='rollover_flat').sum()) if len(l) else 0
 return {k:r.get(k) for k in ('trades','return_pct','monthly_net_pct','max_drawdown_pct','win_rate','profit_factor','total_swap_usd','rollover_events','rollover_flat_exits','tpm')}
def main():
 full,meta=load_ohlc(ROOT/'data/raw/GOLD m5.txt');recent,recent_meta=load_ohlc(ROOT/'data/raw/XAUUSD_o_M5_202606010105_202607211355.csv')
 out={'policy':'Verified XAUUSD_o swaps accrue at 21:00 UTC (server UTC+3 midnight). Flat variant exits any active position at 20:55 UTC. No signal or risk parameter changes.','full_data':meta,'recent_data':recent_meta,'results':{}}
 for label,df in {'historical':full,'recent_holdout_source':recent}.items():
  out['results'][label]={}
  for name,x in build_streams(df).items():out['results'][label][name]={'accrue_swap':run(x,name,False),'flat_before_rollover':run(x,name,True)}
 p=ROOT/'reports/indicator_audits/ROLLOVER_POLICY_MATRIX.json';p.write_text(json.dumps(out,indent=2,default=str));print(json.dumps(out,indent=2,default=str))
if __name__=='__main__':main()
