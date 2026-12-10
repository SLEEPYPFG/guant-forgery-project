"""First-pass causal audit of m5v2_A. Uses prior completed-bar values for every decision."""
from pathlib import Path
import json, sys
import numpy as np, pandas as pd
sys.path.insert(0,str(Path(__file__).parents[2]))
from core.data import load_ohlc
from core.strategy import atr, adx
from core.risk import RiskConfig
from core.engine import ExecutionConfig, PaperBroker
from core.validation import validate

DATA=Path(__file__).parents[2]/'data/raw/GOLD m5.txt'

def halftrend(df, amp=2):
    h,l,c=df.high.to_numpy(),df.low.to_numpy(),df.close.to_numpy(); n=len(df)
    direction=np.zeros(n,dtype=int); next_trend=0; max_low=l[0]; min_high=h[0]
    hma=pd.Series(h).rolling(amp,min_periods=amp).mean().to_numpy(); lma=pd.Series(l).rolling(amp,min_periods=amp).mean().to_numpy()
    for i in range(1,n):
        hi=np.max(h[max(0,i-amp+1):i+1]); lo=np.min(l[max(0,i-amp+1):i+1])
        if next_trend==1:
            max_low=max(lo,max_low)
            if not np.isnan(hma[i]) and hma[i]<max_low and c[i]<l[i-1]: direction[i]=1; next_trend=0; min_high=h[i]
            else: direction[i]=direction[i-1]
        else:
            min_high=min(hi,min_high)
            if not np.isnan(lma[i]) and lma[i]>min_high and c[i]>h[i-1]: direction[i]=0; next_trend=1; max_low=l[i]
            else: direction[i]=direction[i-1]
    return direction

def build(df,use_adx=True,use_chop=True,use_movement=True,use_sr=False):
    o=df.copy(); o['atr']=atr(o,14); o['adx']=adx(o,14); n=len(o); d=halftrend(o,2)
    tr=pd.concat([o.high-o.low,(o.high-o.close.shift()).abs(),(o.low-o.close.shift()).abs()],axis=1).max(axis=1)
    chop=100*np.log10(tr.rolling(14).sum()/(o.high.rolling(14).max()-o.low.rolling(14).min()).replace(0,np.nan))/np.log10(14)
    mov=o.high.rolling(15).max()-o.low.rolling(15).min()
    dh=o.high.rolling(20).max(); dl=o.low.rolling(20).min()
    raw=np.zeros(n,dtype=int); pos=0; last=-9999; had_buy=had_sell=False
    # decision on t-1, execution signal appears t. All filters reference t-1.
    for i in range(200,n):
        j=i-1
        quality=((not use_adx or (pd.notna(o.adx.iloc[j]) and o.adx.iloc[j]>=15)) and
                 (not use_chop or (pd.notna(chop.iloc[j]) and chop.iloc[j]<58)) and
                 (not use_movement or (pd.notna(mov.iloc[j]) and mov.iloc[j]>=9)))
        long_break=(not use_sr) or (o.close.iloc[j]>dh.iloc[j-1] and o.close.iloc[j-1]<=dh.iloc[j-1])
        short_break=(not use_sr) or (o.close.iloc[j]<dl.iloc[j-1] and o.close.iloc[j-1]>=dl.iloc[j-1])
        if pos==1 and d[j]==1: pos=0
        if pos==-1 and d[j]==0: pos=0
        if pos==0 and i-last>=5 and quality:
            if d[j]==0 and not had_buy and long_break:
                raw[i]=1;pos=1;last=i;had_buy=True;had_sell=False
            elif d[j]==1 and not had_sell and short_break:
                raw[i]=-1;pos=-1;last=i;had_sell=True;had_buy=False
    o['raw_signal']=raw
    # raw is assigned on execution bar deliberately; no second shift.
    o['exec_signal']=raw
    return o

def metrics(name,df):
    risk=RiskConfig(initial_equity=10_000,risk_pct=.005,max_drawdown_pct=.20,daily_loss_pct=.03,max_lots=2)
    ex=ExecutionConfig(spread=.30,slippage=.10,commission_per_lot=5,partial_fraction=.30,breakeven_r=1,trail_atr=1.5,max_bars=120)
    t,_,s=PaperBroker(risk,ex).run(df); v=validate(df,risk,ex)
    s.update({'name':name,'signals':int((df.exec_signal!=0).sum()),'causality_pass':v['causality_pass'],'stress_2x_return':v['cost_stress'][1]['return_pct'],'stress_3x_return':v['cost_stress'][2]['return_pct'],'mc_p95_dd':v['monte_carlo_p95_dd']})
    return s

def main():
    df,manifest=load_ohlc(DATA)
    cases=[('HT2 only',False,False,False,False),('HT2+ADX+CHOP+MOV',True,True,True,False),('Full stated filter set (+Donchian proxy)',True,True,True,True),('HT2+ADX+CHOP (no movement)',True,True,False,False)]
    result={'data':manifest,'method':'All entry decisions use completed bar t-1; paper entry occurs at open t; stop-first intrabar rule; default risk 0.5%; this is not Pine parity certification.','results':[]}
    for c in cases: result['results'].append(metrics(c[0],build(df,*c[1:])))
    out=Path(__file__).parents[2]/'reports/indicator_audits/m5v2_A_first_pass_results.json';out.write_text(json.dumps(result,indent=2,default=str));print(json.dumps(result,indent=2,default=str))
if __name__=='__main__': main()
