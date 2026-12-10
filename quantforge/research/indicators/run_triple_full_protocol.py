"""Triple's equivalent of the V8 candidate-development protocol.

This is deliberately a small, declared hypothesis set—not a broad parameter
search. It applies the same causal execution engine, cost stress, quality-gate,
no-churn state, holdout and $1k single-unit lenses used for V8.
"""
from pathlib import Path
import sys, json, importlib.util
import numpy as np
import pandas as pd
ROOT=Path(__file__).parents[2]; sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.execution_lab import ExecutionProfile, run_execution_lab
from core.litefinance_mock import LiteFinanceMockProfile


def module(name,path):
    sp=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m

def enriched_triple(df):
    triple=module('qf_triple_protocol',ROOT/'research/indicators/test_triple_merged.py')
    o=triple.build(df).copy()
    n=len(o); ha_c=(o.open+o.high+o.low+o.close).to_numpy()/4;ha_o=np.empty(n);ha_o[0]=(o.open.iloc[0]+o.close.iloc[0])/2
    for i in range(1,n): ha_o[i]=(ha_o[i-1]+ha_c[i-1])/2
    ha_h=np.maximum(o.high.to_numpy(),np.maximum(ha_o,ha_c));ha_l=np.minimum(o.low.to_numpy(),np.minimum(ha_o,ha_c))
    tia_h=pd.Series(ha_h).ewm(span=52,adjust=False).mean();tia_l=pd.Series(ha_l).ewm(span=52,adjust=False).mean()
    # Fields are shifted to decision candle t-1 because exec_signal is at t.
    body=(o.close-o.open).abs()/o.atr.replace(0,np.nan)
    movement=(o.high.rolling(10).max()-o.low.rolling(10).min())/o.atr.replace(0,np.nan)
    long_ext=(np.minimum(o.open,o.close)-tia_h)/o.atr.replace(0,np.nan)
    short_ext=(tia_l-np.maximum(o.open,o.close))/o.atr.replace(0,np.nan)
    # exec_signal sits on entry bar t; select the signal side, then inspect
    # source features from completed decision bar t-1.
    o['native_extension_atr']=np.where(o.exec_signal==1,long_ext.shift(1),np.where(o.exec_signal==-1,short_ext.shift(1),np.nan))
    o['native_body_atr']=body.shift(1);o['native_movement_atr']=movement.shift(1)
    return o

def profile(name, reverse='ignore', partial=.20, maxhold=72):
    return ExecutionProfile(name=name,stop_mode='fixed',stop_value=16,target_mode='fixed',target_value=16,
        partial_fraction=partial,partial_target_r=1,breakeven_r=1/16,
        trail_mode='step',trail_delay_bars=5,trail_step_trigger=3,trail_step_size=4,
        max_hold_bars=maxhold,reverse_mode=reverse)

def metrics(df, p, risk=.0075, friction=1):
    mock=LiteFinanceMockProfile(); ledger,r=run_execution_lab(df,p,mock.costs(friction),initial_equity=10000,risk_pct=risk)
    days=max((df.time.iloc[-1]-df.time.iloc[0]).total_seconds()/86400,1)
    r.update(monthly_net_pct=r['return_pct']/(days/30.4375),tpm=r['trades']/(days/30.4375),friction=friction)
    return ledger,r

def filtered(o, key):
    x=o.copy(); valid=pd.Series(True,index=x.index)
    if key=='extension_1atr': valid=x.native_extension_atr<=1
    elif key=='extension_1_5atr': valid=x.native_extension_atr<=1.5
    elif key=='body_025atr': valid=x.native_body_atr>=.25
    elif key=='native_quality_combo': valid=(x.native_extension_atr<=1.5)&(x.native_body_atr>=.25)&(x.native_movement_atr>=1.2)
    if key!='baseline': x.loc[~valid,'exec_signal']=0
    return x

def compact(r):
    return {k:r.get(k) for k in ('profile','trades','return_pct','monthly_net_pct','max_drawdown_pct','win_rate','profit_factor','tpm','friction')}

def main():
    df,meta=load_ohlc(ROOT/'data/raw/GOLD m5.txt'); base=enriched_triple(df)
    # Native quality ablation: all thresholds are predeclared and conceptually
    # tied to Triple's own TIA/body/movement features, not borrowed indicator lore.
    quality={}
    candidates={}
    for key in ('baseline','extension_1atr','extension_1_5atr','body_025atr','native_quality_combo'):
        x=filtered(base,key);_,r=metrics(x,profile('Triple_'+key));r['signals']=int((x.exec_signal!=0).sum());quality[key]=compact(r)|{'signals':r['signals']};candidates[key]=x
    # Execution-state ablation on unfiltered native Triple stream. This is the
    # same no-churn question V8 underwent; no reversal is assumed beneficial.
    exits={}
    for name,rev,hold in (('ignore_72','ignore',72),('ignore_48','ignore',48),('exit_opposite_72','exit_only',72),('reverse_72','reverse',72)):
        _,r=metrics(base,profile('Triple_'+name,rev,maxhold=hold));exits[name]=compact(r)
    # Select no profile automatically. For stress/holdout we report the two
    # pre-existing baseline candidates: native baseline and the conservative
    # extension-only candidate, avoiding a hidden best-of-many promotion.
    stress={};holdout={}
    # The full historical GOLD M5 file ends before the separately supplied,
    # non-overlapping XAUUSD holdout. Rebuild features on that second file;
    # never pretend a slice beyond the first file exists.
    recent,_=load_ohlc(ROOT/'data/raw/XAUUSD_o_M5_202606010105_202607211355.csv')
    recent=enriched_triple(recent)
    for key in ('baseline','extension_1_5atr'):
        x=candidates[key]; stress[key]=[]
        for f in (1,2,3): _,r=metrics(x,profile('Triple_'+key),friction=f);stress[key].append(compact(r))
        h=filtered(recent,key);_,r=metrics(h,profile('Triple_'+key));r['start']=str(h.time.iloc[0]);r['end']=str(h.time.iloc[-1]);holdout[key]=compact(r)|{'start':r['start'],'end':r['end']}
    # Exact .01-equivalent single-unit risk form at the provisional 100oz
    # contract and 16-point stop: $16/$1000 = 1.6% before adverse details.
    account={}
    for key in ('baseline','extension_1_5atr'):
        x=candidates[key];_,r=metrics(x,profile('Triple_single_'+key,partial=0),risk=.016); account[key]=compact(r)|{'model':'$1,000, one .01-equivalent unit, 1.6% initial stop risk; provisional contract/tick assumptions'}
    out={'protocol':'Triple full candidate protocol, matched to V8 research lenses; chart-timeframe only; no MTF claim.', 'data':meta,
         'quality_ablation':quality,'execution_state_ablation':exits,'cost_stress':stress,'pure_nonoverlap_holdout':holdout,'account_specific_single_unit':account,
         'limitations':['No TradingView trace reconciliation yet.','LiteFinance symbol metadata remains provisional.','This is a declared small ablation set, not a parameter-optimization certificate.','No profile is automatically promoted from these results.']}
    path=ROOT/'reports/indicator_audits/TRIPLE_FULL_PROTOCOL.json';path.write_text(json.dumps(out,indent=2,default=str));print(json.dumps(out,indent=2,default=str))
if __name__=='__main__': main()
