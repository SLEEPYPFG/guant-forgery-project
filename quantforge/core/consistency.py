"""One-piece strategy integrity checks.

Prevents dashboard/signal/execution drift by requiring all reported metrics to
come from the same immutable trade ledger and configuration hash.
"""
from __future__ import annotations
from dataclasses import asdict, is_dataclass
from hashlib import sha256
import json
import pandas as pd

def config_hash(config) -> str:
    value=asdict(config) if is_dataclass(config) else config
    return sha256(json.dumps(value,sort_keys=True,default=str).encode()).hexdigest()[:16]

def reconcile_ledger(trades: pd.DataFrame, initial_equity: float, reported_final_equity: float | None=None) -> dict:
    pnl=float(trades.pnl.sum()) if len(trades) and 'pnl' in trades else 0.0
    expected=initial_equity+pnl
    ok=reported_final_equity is None or abs(expected-reported_final_equity)<1e-6
    wins=trades[trades.pnl>0] if len(trades) else trades
    losses=trades[trades.pnl<0] if len(trades) else trades
    return {'ledger_rows':len(trades),'ledger_pnl':pnl,'expected_final_equity':expected,'reported_final_equity':reported_final_equity,'equity_reconciles':ok,'win_rate':len(wins)/len(trades) if len(trades) else 0.0,'profit_factor':float(wins.pnl.sum()/abs(losses.pnl.sum())) if len(losses) else None}

def dashboard_payload(trades: pd.DataFrame, initial_equity: float, config) -> dict:
    """Only permitted source for a QuantForge dashboard metric display."""
    return {'config_hash':config_hash(config),'metrics':reconcile_ledger(trades,initial_equity)}
