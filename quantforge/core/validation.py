from __future__ import annotations
import numpy as np, pandas as pd
from .engine import PaperBroker, ExecutionConfig
from .risk import RiskConfig

def validate(df, risk:RiskConfig, ex:ExecutionConfig):
    trades,curve,base=PaperBroker(risk,ex).run(df)
    # Causality: changing the second half must not alter closed trades before its boundary.
    split=len(df)//2; pert=df.copy(); pert.loc[split:,['open','high','low','close']] *= 1.15
    p_trades,_,_=PaperBroker(risk,ex).run(pert)
    cut=df.time.iloc[split]
    a=trades[trades.exit_time<cut] if len(trades) else trades
    b=p_trades[p_trades.exit_time<cut] if len(p_trades) else p_trades
    causal=len(a)==len(b) and (len(a)==0 or np.allclose(a.pnl.values,b.pnl.values))
    costs=[]
    for multiplier in (1,2,3,5):
        x=ExecutionConfig(**{**ex.__dict__,"spread":ex.spread*multiplier,"slippage":ex.slippage*multiplier,"commission_per_lot":ex.commission_per_lot*multiplier})
        _,_,s=PaperBroker(risk,x).run(df); costs.append({"multiplier":multiplier,**s})
    wf=[]
    for start in range(max(400,len(df)//2),len(df)-200,200):
        _,_,s=PaperBroker(risk,ex).run(df.iloc[start:start+200].copy()); wf.append(s['return_pct'])
    if len(trades):
        rng=np.random.default_rng(42); maxdds=[]
        for _ in range(500):
            p=rng.permutation(trades.pnl.values); eq=risk.initial_equity+np.cumsum(p); pk=np.maximum.accumulate(np.r_[risk.initial_equity,eq]); maxdds.append(float(np.max((pk-np.r_[risk.initial_equity,eq])/pk*100)))
    else: maxdds=[]
    return {"summary":base,"causality_pass":bool(causal),"cost_stress":costs,"walk_forward_returns":wf,"monte_carlo_p95_dd":float(np.percentile(maxdds,95)) if maxdds else None}
