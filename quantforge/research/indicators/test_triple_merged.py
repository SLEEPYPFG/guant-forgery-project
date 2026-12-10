from pathlib import Path
import sys,json,importlib.util,numpy as np,pandas as pd
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc
from core.risk import RiskConfig
from core.strategy import atr
from core.engine import PaperBroker,ExecutionConfig
s=importlib.util.spec_from_file_location('a',ROOT/'research/indicators/test_m5v2_a.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)

def build(df):
    """Causal chart-timeframe-only Triple reconstruction.

    The original MTF branch is deliberately absent: its higher timeframe timing
    has not passed the completed-candle parity rebuild.
    """
    o=df.copy();o['atr']=atr(o,14);n=len(o);hao=np.empty(n);hac=(o.open+o.high+o.low+o.close).to_numpy()/4;hao[0]=(o.open.iloc[0]+o.close.iloc[0])/2
    for i in range(1,n):hao[i]=(hao[i-1]+hac[i-1])/2
    hah=np.maximum(o.high.to_numpy(),np.maximum(hao,hac));hal=np.minimum(o.low.to_numpy(),np.minimum(hao,hac))
    ma_o=pd.Series(hao).ewm(span=52,adjust=False).mean();ma_c=pd.Series(hac).ewm(span=52,adjust=False).mean();ma_h=pd.Series(hah).ewm(span=52,adjust=False).mean();ma_l=pd.Series(hal).ewm(span=52,adjust=False).mean();bull=(ma_c-ma_o)>0
    d1=a.halftrend(o,2);d2=a.halftrend(o,4);move=o.high.rolling(10).max()-o.low.rolling(10).min();raw=np.zeros(n,dtype=int);hadb=hads=False
    for i in range(200,n):
        j=i-1;bodylo=min(o.open.iloc[j],o.close.iloc[j]);bodyhi=max(o.open.iloc[j],o.close.iloc[j])
        if d1[j]!=0 or d2[j]!=0:hadb=False
        if d1[j]!=1 or d2[j]!=1:hads=False
        if d1[j]==0 and d2[j]==0 and bull.iloc[j] and bodylo>ma_c.iloc[j] and bodylo>ma_h.iloc[j] and move.iloc[j]>20 and not hadb: raw[i]=1;hadb=True
        elif d1[j]==1 and d2[j]==1 and not bull.iloc[j] and bodyhi<ma_c.iloc[j] and bodyhi<ma_l.iloc[j] and move.iloc[j]>20 and not hads:raw[i]=-1;hads=True
    o['raw_signal']=raw;o['exec_signal']=raw;return o

def main():
    df,m=load_ohlc(ROOT/'data/raw/GOLD m5.txt');x=build(df);risk=RiskConfig(initial_equity=10000,risk_pct=.005,max_drawdown_pct=.20,daily_loss_pct=.03,max_lots=2);ex=ExecutionConfig(spread=.30,slippage=.10,commission_per_lot=5,partial_fraction=.3,breakeven_r=1,trail_atr=1.5,max_bars=120);_,_,r=PaperBroker(risk,ex).run(x);r.update(data=m,signals=int((x.exec_signal!=0).sum()),method='Chart-timeframe EMA52 Heikin-Ashi TIA proxy plus dual HalfTrend. Next-bar execution; no MTF signal claim.');p=ROOT/'reports/indicator_audits/triple_merged_first_pass_results.json';p.write_text(json.dumps(r,indent=2,default=str));print(json.dumps(r,indent=2,default=str))

if __name__=='__main__': main()
