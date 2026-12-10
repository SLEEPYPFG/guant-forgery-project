"""Broker-calibrated, read-only virtual execution reference for Triple SR V1.2.

This is the Python golden ledger that the later MT5 virtual monitor must match.
No broker connection/order operation exists in this script.
"""
from pathlib import Path
import sys,json
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.triple_v1_2 import build
from core.execution_lab import ExecutionProfile,run_execution_lab
from core.litefinance_mock import LiteFinanceMockProfile

def profile():
 return ExecutionProfile(name='TRIPLE_SR_V1_2_SINGLE_VIRTUAL',stop_mode='fixed',stop_value=16,target_mode='fixed',target_value=16,partial_fraction=0,partial_target_r=1,breakeven_r=1/16,trail_mode='step',trail_delay_bars=5,trail_step_trigger=3,trail_step_size=4,max_hold_bars=72,reverse_mode='ignore',rollover_flat_utc_hour=20,rollover_flat_utc_minute=55)
def prepare(path):
 df,meta=load_ohlc(path);x=build(df)
 # A signal eligible exactly at the 20:55 UTC forced-flat boundary is suppressed.
 x.loc[(x.time.dt.hour==20)&(x.time.dt.minute==55),'exec_signal']=0
 return x,meta
def run(x):
 led,r=run_execution_lab(x,profile(),LiteFinanceMockProfile().costs(),initial_equity=1000,risk_pct=.016)
 days=max((x.time.iloc[-1]-x.time.iloc[0]).total_seconds()/86400,1)
 r['monthly_net_pct']=r['return_pct']/(days/30.4375);r['tpm']=r['trades']/(days/30.4375);r['signals']=int((x.exec_signal!=0).sum())
 r['exit_reasons']=led.reason.value_counts().to_dict() if len(led) else {}
 return led,r
def main():
 sources={'historical':ROOT/'data/raw/GOLD m5.txt','recent_source':ROOT/'data/raw/XAUUSD_o_M5_202606010105_202607211355.csv'}
 out={'candidate':'TRIPLE_SR_V1_2 account-form virtual execution; .01-equivalent 1.6% initial risk, verified XAUUSD_o commission/swap, no broker orders','results':{}}
 for name,path in sources.items():
  x,meta=prepare(path);ledger,r=run(x);out['results'][name]={'data':meta,'summary':r};ledger.to_csv(ROOT/f'reports/indicator_audits/TRIPLE_SR_V1_2_VIRTUAL_LEDGER_{name}.csv',index=False)
 (ROOT/'reports/indicator_audits/TRIPLE_SR_V1_2_VIRTUAL_EXECUTION.json').write_text(json.dumps(out,indent=2,default=str));print(json.dumps(out,indent=2,default=str))
if __name__=='__main__':main()
