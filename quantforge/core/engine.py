from __future__ import annotations
from dataclasses import dataclass, asdict
import pandas as pd
import numpy as np
from .risk import RiskConfig, RiskGovernor
from .strategy import TrendConfig

@dataclass(frozen=True)
class ExecutionConfig:
    spread: float = .30
    slippage: float = .10
    commission_per_lot: float = 5.0
    partial_fraction: float = 0.0  # 20-30% of 0.01 is illegal. POL-10: no clip.
    breakeven_r: float = 1.0
    trail_atr: float = 1.5
    max_bars: int = 120

class PaperBroker:
    """Causal, single-position OHLC paper broker. Stop wins any same-bar stop/target tie."""
    def __init__(self, risk: RiskConfig, execution: ExecutionConfig): self.risk_cfg,self.ex=risk,execution
    def run(self, df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
        gov=RiskGovernor(self.risk_cfg); equity=self.risk_cfg.initial_equity; day=None; pos=None; ledger=[]; curve=[]
        for i,row in df.iterrows():
            d=row.time.date()
            if day != d: gov.new_day(equity); day=d
            allowed,reason=gov.check(equity)
            if pos:
                pos['bars'] += 1
                side=pos['side']; stop,target=pos['stop'],pos['target']
                stop_hit = row.low <= stop if side==1 else row.high >= stop
                target_hit = row.high >= target if side==1 else row.low <= target
                exit_px=None; why=None
                # Worst-case intrabar ordering: stop always wins where both are reachable.
                if stop_hit: exit_px=stop-self.ex.slippage*side; why='stop' if not target_hit else 'stop_tie'
                elif target_hit and not pos['partial']:
                    partial_lots=pos['lots']*self.ex.partial_fraction
                    pnl=(target-pos['entry'])*side*partial_lots*self.risk_cfg.contract_size-self.ex.commission_per_lot*partial_lots
                    equity += pnl; pos['partial']=True; pos['realized']=pnl
                    pos['stop']=pos['entry'] + side*self.ex.breakeven_r*pos['risk']
                    pos['trail']=pos['stop']
                elif pos['partial']:
                    candidate = row.close-side*self.ex.trail_atr*row.atr
                    pos['trail']=max(pos['trail'],candidate) if side==1 else min(pos['trail'],candidate)
                    # trail is set only after current-bar stop decision; it cannot fill retroactively.
                    pos['stop']=pos['trail']
                if exit_px is None and pos['bars'] >= self.ex.max_bars:
                    exit_px=row.close-self.ex.slippage*side; why='time'
                if exit_px is not None:
                    lots=pos['lots']*(1-self.ex.partial_fraction if pos['partial'] else 1)
                    pnl=(exit_px-pos['entry'])*side*lots*self.risk_cfg.contract_size-self.ex.commission_per_lot*lots
                    equity += pnl; total=pos.get('realized',0)+pnl
                    ledger.append({"entry_time":pos['time'],"exit_time":row.time,"side":"long" if side==1 else "short","entry":pos['entry'],"exit":exit_px,"lots":pos['lots'],"pnl":total,"r":total/(self.risk_cfg.initial_equity*self.risk_cfg.risk_pct),"reason":why,"bars":pos['bars']})
                    pos=None
            elif allowed and row.exec_signal != 0 and pd.notna(row.atr):
                side=int(row.exec_signal); dist=float(row.atr)*2.0
                lots=gov.lots(equity,dist)
                if lots:
                    entry=row.open+side*(self.ex.spread/2+self.ex.slippage)
                    pos={"side":side,"entry":entry,"time":row.time,"risk":dist,"stop":entry-side*dist,"target":entry+side*dist*2,"lots":lots,"partial":False,"bars":0}
            curve.append({"time":row.time,"equity":equity,"open_position":bool(pos),"status":reason})
        # Do not silently count an unclosed trade. Explicitly mark-to-market only in report.
        trades=pd.DataFrame(ledger); ec=pd.DataFrame(curve)
        peak=ec.equity.cummax(); dd=(ec.equity/peak-1)*100
        summary={"start_equity":self.risk_cfg.initial_equity,"end_equity":float(equity),"return_pct":float((equity/self.risk_cfg.initial_equity-1)*100),"max_drawdown_pct":float(abs(dd.min())) if len(dd) else 0,"trades":len(trades),"open_position_at_end":bool(pos)}
        if len(trades):
            wins=trades[trades.pnl>0]; losses=trades[trades.pnl<0]
            summary.update({"win_rate":float(len(wins)/len(trades)),'profit_factor':float(wins.pnl.sum()/abs(losses.pnl.sum())) if len(losses) else None,"avg_r":float(trades.r.mean())})
        return trades,ec,summary
