"""Terminal-calibrated swap exposure diagnostic for account-form V8 and Triple.

Rollover is assumed at 00:00 LiteFinance server time (UTC+3), i.e. 21:00 UTC.
This does not alter signal/exit parameters; it counts historical trades that
would have crossed a financing rollover under the verified symbol schedule.
"""
from pathlib import Path
import sys,importlib.util,json
import pandas as pd, numpy as np
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.execution_lab import ExecutionProfile,run_execution_lab
from core.litefinance_mock import LiteFinanceMockProfile
from core.entry_quality import score_completed_bar

def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def profile(name):return ExecutionProfile(name=name,stop_mode='fixed',stop_value=16,target_mode='fixed',target_value=16,partial_fraction=0,partial_target_r=1,breakeven_r=1/16,trail_mode='step',trail_delay_bars=5,trail_step_trigger=3,trail_step_size=4,max_hold_bars=72,reverse_mode='ignore')
def rollover_cost(entry,exit,side):
 # Generate server-midnight timestamps as UTC 21:00. A rollover on UTC date D
 # begins server date D+1; Wednesday server date carries triple financing.
 cost=0.;n=0;triple=0
 start=entry.floor('D')-pd.Timedelta(days=1);end=exit.ceil('D')+pd.Timedelta(days=1)
 for d in pd.date_range(start,end,freq='D',tz='UTC'):
  r=d+pd.Timedelta(hours=21)
  if entry<r<=exit:
   server_day=(r+pd.Timedelta(hours=3)).weekday() # Mon=0, Wed=2
   mult=3 if server_day==2 else 1
   # verified points converted at .01 lot: tick=$1/lot*.01 lot=$.01/point
   base=(-89.136 if side==1 else 3.45)*.01
   cost+=base*mult;n+=1;triple+=int(mult==3)
 return cost,n,triple
def main():
 df,meta=load_ohlc(ROOT/'data/raw/GOLD m5.txt')
 v=load('v_swap',ROOT/'research/indicators/test_v8_live.py').build(df,True)
 tr=pd.concat([v.high-v.low,(v.high-v.close.shift()).abs(),(v.low-v.close.shift()).abs()],axis=1).max(axis=1);den=v.high.rolling(14).max()-v.low.rolling(14).min();v['chop']=100*np.log10(tr.rolling(14).sum()/den.replace(0,np.nan))/np.log10(14)
 q=score_completed_bar(v).quality_score;ema=v.close.ewm(span=20,adjust=False).mean();keep=(q.shift(1)>=4)&(((v.close-ema).abs()/v.atr).shift(1)<=1);v.loc[~keep,'exec_signal']=0
 p=load('t_swap',ROOT/'research/indicators/run_triple_full_protocol.py');t=p.filtered(p.enriched_triple(df),'extension_1_5atr')
 result={'data':meta,'rollover_assumption':'00:00 server UTC+3 = 21:00 UTC; Wednesday triple swap; verified swaps in points; .01-lot account form.','candidates':{}}
 for name,x in {'V8_quality_single_runner':v,'TRIPLE_extension_single_runner':t}.items():
  led,r=run_execution_lab(x,profile(name),LiteFinanceMockProfile().costs(),initial_equity=1000,risk_pct=.016)
  rows=[]
  for z in led.itertuples():
   c,n,w=rollover_cost(z.entry_time,z.exit_time,z.side);rows.append((c,n,w))
  led['swap_usd']=[a for a,b,c in rows];led['rollovers']=[b for a,b,c in rows];led['wednesday_triple_rollovers']=[c for a,b,c in rows]
  gross=float(led.pnl.sum());net=gross+float(led.swap_usd.sum())
  result['candidates'][name]={'closed_trades':len(led),'trades_crossing_rollover':int((led.rollovers>0).sum()),'rollover_events':int(led.rollovers.sum()),'wednesday_triple_events':int(led.wednesday_triple_rollovers.sum()),'total_swap_usd':float(led.swap_usd.sum()),'gross_pnl_before_swap_usd':gross,'pnl_after_swap_usd':net,'swap_impact_pct_of_initial_equity':float(led.swap_usd.sum()/10),'largest_single_trade_swap_usd':float(led.swap_usd.min() if len(led) else 0)}
 out=ROOT/'reports/indicator_audits/SWAP_ROLLOVER_EXPOSURE.json';out.write_text(json.dumps(result,indent=2,default=str));print(json.dumps(result,indent=2,default=str))
if __name__=='__main__':main()
