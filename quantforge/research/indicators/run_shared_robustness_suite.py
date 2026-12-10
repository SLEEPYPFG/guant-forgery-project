"""Shared robustness suite for V8 and Triple using supplied GOLD M5 history.

No parameters are tuned here. The same fixed execution profile and four
predeclared diagnostics are applied to each candidate:
1) canonical chronological windows, 2) one-bar delayed entry sensitivity,
3) post-gap entry removal sensitivity, 4) sequence-bootstrap ledger stress.
"""
from pathlib import Path
import sys, importlib.util, json
import numpy as np
import pandas as pd
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.execution_lab import ExecutionProfile,run_execution_lab
from core.litefinance_mock import LiteFinanceMockProfile
from core.entry_quality import score_completed_bar

def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def profile(name):
 return ExecutionProfile(name=name,stop_mode='fixed',stop_value=16,target_mode='fixed',target_value=16,partial_fraction=.20,partial_target_r=1,breakeven_r=1/16,trail_mode='step',trail_delay_bars=5,trail_step_trigger=3,trail_step_size=4,max_hold_bars=72,reverse_mode='ignore')
def run(x,name):
 ledger,r=run_execution_lab(x,profile(name),LiteFinanceMockProfile().costs(),initial_equity=10000,risk_pct=.0075)
 days=max((x.time.iloc[-1]-x.time.iloc[0]).total_seconds()/86400,1)
 r['monthly_net_pct']=r['return_pct']/(days/30.4375);r['tpm']=r['trades']/(days/30.4375)
 return ledger,r
def slim(r):return {k:r.get(k) for k in ('trades','return_pct','monthly_net_pct','max_drawdown_pct','win_rate','profit_factor','tpm')}
def bootstrap(ledger, seed=20260808, paths=1000):
 """IID trade-order reshuffle. Describes concentration/sequence sensitivity,
 not a future-return probability or a market simulation."""
 pnl=ledger.pnl.to_numpy(float);n=len(pnl);rng=np.random.default_rng(seed);rets=[];dds=[]
 if not n:return {'paths':paths,'note':'no closed trades'}
 for _ in range(paths):
  p=rng.choice(pnl,size=n,replace=True);eq=10000+np.cumsum(p);peak=np.maximum.accumulate(np.r_[10000,eq])[:-1];dd=np.max((peak-eq)/peak*100)
  rets.append((eq[-1]/10000-1)*100);dds.append(dd)
 return {'paths':paths,'seed':seed,'return_pct_p05':float(np.percentile(rets,5)),'return_pct_p50':float(np.percentile(rets,50)),'return_pct_p95':float(np.percentile(rets,95)),'max_dd_pct_p50':float(np.percentile(dds,50)),'max_dd_pct_p95':float(np.percentile(dds,95)),'max_dd_pct_p99':float(np.percentile(dds,99)),'note':'IID bootstrap of historical closed-trade P&L; ignores regime order and is not a forecast.'}
def variants(x):
 out={'canonical':x.copy()}
 # An order withheld for one extra full M5 bar (not a fictional millisecond model).
 d=x.copy();d['exec_signal']=d.exec_signal.shift(1).fillna(0).astype(int);out['one_full_bar_delay']=d
 # Remove an entry at t if the data interval from t-1 exceeds 15 min (3x M5).
 g=x.copy();gap=g.time.diff()>pd.Timedelta(minutes=15);g.loc[gap,'exec_signal']=0;out['post_gap_entry_removed']=g
 return out
def main():
 df,meta=load_ohlc(ROOT/'data/raw/GOLD m5.txt')
 # Locked quality-gated forms: V8 uses its documented q>=4 / EMA20-extension
 # construct; Triple uses its declared native TIA-extension<=1.5ATR construct.
 v8=load('v8_robust',ROOT/'research/indicators/test_v8_live.py').build(df,True)
 tr=pd.concat([v8.high-v8.low,(v8.high-v8.close.shift()).abs(),(v8.low-v8.close.shift()).abs()],axis=1).max(axis=1)
 den=v8.high.rolling(14).max()-v8.low.rolling(14).min()
 v8['chop']=100*np.log10(tr.rolling(14).sum()/den.replace(0,np.nan))/np.log10(14)
 q=score_completed_bar(v8).quality_score
 ema20=v8.close.ewm(span=20,adjust=False).mean()
 v8_quality=(q.shift(1)>=4)&(((v8.close-ema20).abs()/v8.atr).shift(1)<=1)
 v8.loc[~v8_quality,'exec_signal']=0
 proto=load('tri_proto_robust',ROOT/'research/indicators/run_triple_full_protocol.py')
 tri=proto.filtered(proto.enriched_triple(df),'extension_1_5atr')
 streams={'V8_quality_gated_no_churn':v8,'TRIPLE_native_extension_quality':tri}
 dates=[('2025-03-01','2025-06-01'),('2025-06-01','2025-09-01'),('2025-09-01','2025-12-01'),('2025-12-01','2026-03-01'),('2026-03-01','2026-06-01')]
 result={'purpose':'Same fixed-profile robustness diagnostics on supplied GOLD M5 data. No retuning or candidate selection occurs in this suite.','data':meta,'execution':'SL16 / 20-80 target16 runner / +1 lock / delayed 3-4 step trail / 72 bars / ignore opposite / provisional Classic mock costs','candidates':{}}
 for name,x in streams.items():
  allruns={};ledgers={}
  for variant,z in variants(x).items():
   led,r=run(z,name+'_'+variant);allruns[variant]=slim(r);allruns[variant]['signals']=int((z.exec_signal!=0).sum());ledgers[variant]=led
  windows=[]
  for start,end in dates:
   z=x[(x.time>=pd.Timestamp(start,tz='UTC'))&(x.time<pd.Timestamp(end,tz='UTC'))].copy()
   _,r=run(z,name+'_window');q=slim(r);q.update(start=start,end=end,window_pass=bool(q['monthly_net_pct']>=5 and (q['profit_factor'] or 0)>=1.2 and q['max_drawdown_pct']<=15));windows.append(q)
  result['candidates'][name]={'full_sample_sensitivity':allruns,'chronological_windows':windows,'window_pass_rate':sum(w['window_pass'] for w in windows)/len(windows),'sequence_bootstrap':bootstrap(ledgers['canonical'])}
 p=ROOT/'reports/indicator_audits/SHARED_V8_TRIPLE_ROBUSTNESS.json';p.write_text(json.dumps(result,indent=2,default=str));print(json.dumps(result,indent=2,default=str))
if __name__=='__main__':main()
