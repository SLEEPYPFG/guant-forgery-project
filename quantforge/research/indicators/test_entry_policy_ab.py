from pathlib import Path
import sys,json,importlib.util
sys.path.insert(0,str(Path(__file__).parents[2]))
from core.data import load_ohlc
from core.entry_policy import EntryPolicy,apply_entry_policy
from core.risk import RiskConfig
from core.engine import PaperBroker,ExecutionConfig
ROOT=Path(__file__).parents[2]
def imp(n):
 s=importlib.util.spec_from_file_location(n,ROOT/'research/indicators'/f'test_{n}.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
A,B=imp('m5v2_a'),imp('m5v2_b')
def broker(df):
 risk=RiskConfig(initial_equity=10000,risk_pct=.005,max_drawdown_pct=.20,daily_loss_pct=.03,max_lots=2)
 ex=ExecutionConfig(spread=.30,slippage=.10,commission_per_lot=5,partial_fraction=.30,breakeven_r=1,trail_atr=1.5,max_bars=120)
 _,_,r=PaperBroker(risk,ex).run(df);return r
base,_=load_ohlc(ROOT/'data/raw/GOLD m5.txt')
variants={
 'm5v2_A':A.build(base,True,True,True,False),
 'm5v2_B':B.build(base,True,True,True),
}
out={'method':'All signals are generated from completed bars. PaperBroker permits exactly one open position at a time. Cooldown filters are applied before broker entry. The opposite-direction exception is symmetric but can only create a fresh entry once the existing position is closed; reversal-at-open is tested separately before promotion.','results':[]}
for name,df in variants.items():
 for bars in (0,10,20):
  x=df.copy()
  if bars:
   x['exec_signal']=apply_entry_policy(x.exec_signal,policy=EntryPolicy(cooldown_bars=bars,allow_opposite_during_cooldown=True,one_position_at_a_time=True))
  r=broker(x);r.update({'indicator':name,'policy':'one_open_position_only' if bars==0 else f'{bars}-bar cooldown, opposite direction allowed','accepted_signals':int((x.exec_signal!=0).sum())});out['results'].append(r)
p=ROOT/'reports/indicator_audits/entry_policy_AB_results.json';p.write_text(json.dumps(out,indent=2,default=str));print(json.dumps(out,indent=2,default=str))
