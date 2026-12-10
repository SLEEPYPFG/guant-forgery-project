"""UTC-corrected V8 V1.2 signal and virtual-reference recalibration."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.v8_v1_2 import build
from core.execution_lab import ExecutionProfile,run_execution_lab
from core.litefinance_mock import LiteFinanceMockProfile

def profile():return ExecutionProfile(name='V8_V1_2_SINGLE_VIRTUAL',stop_mode='fixed',stop_value=16,target_mode='fixed',target_value=16,partial_fraction=0,breakeven_r=1/16,trail_mode='step',trail_delay_bars=5,trail_step_trigger=3,trail_step_size=4,max_hold_bars=72,reverse_mode='ignore',rollover_flat_utc_hour=20,rollover_flat_utc_minute=55)
def one(path):
 df,meta=load_ohlc(path);x=build(df);x.loc[(x.time.dt.hour==20)&(x.time.dt.minute==55),'exec_signal']=0
 led,r=run_execution_lab(x,profile(),LiteFinanceMockProfile().costs(),1000,.016);days=(x.time.iloc[-1]-x.time.iloc[0]).total_seconds()/86400
 r['signals']=int((x.exec_signal!=0).sum());r['average_monthly_fixed_lot_return_pct']=r['return_pct']/(days/30.4375);r['tpm']=r['trades']/(days/30.4375);r['exit_reasons']=led.reason.value_counts().to_dict() if len(led) else {}
 return x,led,meta,r
def main():
 out={'candidate':'V8 V1.2; raw export UTC+3 normalized to UTC; clock blackout applied in true UTC; quality before state latch','results':{}}
 for name,file in {'historical':ROOT/'data/raw/GOLD m5.txt','recent_source':ROOT/'data/raw/XAUUSD_o_M5_202606010105_202607211355.csv'}.items():
  x,l,m,r=one(file);out['results'][name]={'data':m,'summary':r};x[x.exec_signal!=0][['time','source_server_time','exec_signal','quality_score','ema_extension_atr','adx','chop']].to_csv(ROOT/f'reports/indicator_audits/V8_V1_2_SIGNAL_TRACE_{name}.csv',index=False);l.to_csv(ROOT/f'reports/indicator_audits/V8_V1_2_VIRTUAL_LEDGER_{name}.csv',index=False)
 (ROOT/'reports/indicator_audits/V8_V1_2_RECALIBRATION.json').write_text(json.dumps(out,indent=2,default=str));print(json.dumps(out,indent=2,default=str))
if __name__=='__main__':main()
