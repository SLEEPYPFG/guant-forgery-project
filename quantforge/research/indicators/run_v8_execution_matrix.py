from pathlib import Path
import sys,importlib.util,json
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.execution_lab import ExecutionProfile,CostModel,run_execution_lab
s=importlib.util.spec_from_file_location('v8',ROOT/'research/indicators/test_v8_live.py');v8=importlib.util.module_from_spec(s);s.loader.exec_module(v8)
df,meta=load_ohlc(ROOT/'data/raw/GOLD m5.txt');sig=v8.build(df,False)
profiles=[
 ExecutionProfile(name='single_fixed_20_40',stop_mode='fixed',stop_value=20,target_mode='fixed',target_value=40,partial_fraction=0,trail_mode='none'),
 ExecutionProfile(name='barbell_20_80_BT_24_36_d7',stop_mode='fixed',stop_value=24,target_mode='fixed',target_value=36,partial_fraction=.20,breakeven_r=0.05,trail_mode='step',trail_delay_bars=7,trail_step_trigger=3,trail_step_size=4),
 ExecutionProfile(name='barbell_20_80_live_8_8_d0',stop_mode='fixed',stop_value=8,target_mode='fixed',target_value=8,partial_fraction=.20,breakeven_r=.125,trail_mode='step',trail_delay_bars=0,trail_step_trigger=3,trail_step_size=4),
 ExecutionProfile(name='barbell_30_70_20_40_d5',stop_mode='fixed',stop_value=20,target_mode='fixed',target_value=40,partial_fraction=.30,breakeven_r=.05,trail_mode='step',trail_delay_bars=5,trail_step_trigger=3,trail_step_size=4),
 ExecutionProfile(name='barbell_50_50_20_40_d5',stop_mode='fixed',stop_value=20,target_mode='fixed',target_value=40,partial_fraction=.50,breakeven_r=.05,trail_mode='step',trail_delay_bars=5,trail_step_trigger=3,trail_step_size=4),
 ExecutionProfile(name='single_ATR_capped_2R',stop_mode='atr',stop_value=2,target_mode='r_multiple',target_value=2,partial_fraction=0,trail_mode='none'),
]
out={'data':meta,'signal_stream':'V8 HT2+ADX+CHOP+movement, no clock blackout; causal signal reconstruction','profiles':[]}
for p in profiles:
 t,r=run_execution_lab(sig,p,CostModel(),initial_equity=10000,risk_pct=.005);out['profiles'].append(r)
Path(ROOT/'reports/indicator_audits/V8_execution_matrix.json').write_text(json.dumps(out,indent=2,default=str));print(json.dumps(out,indent=2,default=str))
