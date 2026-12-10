from __future__ import annotations
from dataclasses import dataclass, asdict
import numpy as np
import pandas as pd

@dataclass(frozen=True)
class TrendConfig:
    kama_length: int = 30
    adx_min: float = 18.0
    chop_max: float = 60.0
    movement_length: int = 15
    movement_atr_min: float = 1.0
    atr_length: int = 14
    stop_atr: float = 2.0
    target_r: float = 2.0
    cooldown_bars: int = 5

def atr(df, n=14):
    tr = pd.concat([df.high-df.low, (df.high-df.close.shift()).abs(), (df.low-df.close.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1/n, adjust=False, min_periods=n).mean()
def adx(df, n=14):
    up, down = df.high.diff(), -df.low.diff()
    plus = pd.Series(np.where((up>down)&(up>0), up, 0.), index=df.index).ewm(alpha=1/n, adjust=False).mean()
    minus = pd.Series(np.where((down>up)&(down>0), down, 0.), index=df.index).ewm(alpha=1/n, adjust=False).mean()
    a = atr(df,n).replace(0,np.nan)
    di_p, di_m = 100*plus/a, 100*minus/a
    dx = 100*(di_p-di_m).abs()/(di_p+di_m).replace(0,np.nan)
    return dx.ewm(alpha=1/n, adjust=False, min_periods=n).mean()
def kama(close, n=30):
    er = (close-close.shift(n)).abs()/close.diff().abs().rolling(n).sum().replace(0,np.nan)
    sc = (er.fillna(.0)*(2/3-2/31)+2/31)**2
    out=np.empty(len(close)); out[0]=close.iloc[0]
    for i in range(1,len(close)): out[i]=out[i-1]+sc.iloc[i]*(close.iloc[i]-out[i-1])
    return pd.Series(out,index=close.index)

def signals(df: pd.DataFrame, cfg: TrendConfig) -> pd.DataFrame:
    out=df.copy(); out["atr"]=atr(out,cfg.atr_length); out["adx"]=adx(out,cfg.atr_length); out["kama"]=kama(out.close,cfg.kama_length)
    tr = pd.concat([out.high-out.low,(out.high-out.close.shift()).abs(),(out.low-out.close.shift()).abs()],axis=1).max(axis=1)
    rng=(out.high.rolling(cfg.atr_length).max()-out.low.rolling(cfg.atr_length).min()).replace(0,np.nan)
    out["chop"]=100*np.log10(tr.rolling(cfg.atr_length).sum()/rng)/np.log10(cfg.atr_length)
    movement=out.high.rolling(cfg.movement_length).max()-out.low.rolling(cfg.movement_length).min()
    quality=(out.adx>=cfg.adx_min)&(out.chop<=cfg.chop_max)&(movement>=out.atr*cfg.movement_atr_min)
    raw=np.where(quality&(out.close>out.kama),1,np.where(quality&(out.close<out.kama),-1,0))
    # only first bar of a directional state; all calculations use completed bar
    first=np.where(pd.Series(raw).ne(pd.Series(raw).shift()),raw,0)
    out["raw_signal"]=first
    out["exec_signal"]=pd.Series(first,index=out.index).shift(1).fillna(0).astype(int)
    return out
