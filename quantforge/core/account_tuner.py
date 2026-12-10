"""Layer 2: account feasibility and lot-granularity tuner.

It replays account constraints after strategy quality is evaluated; it does not
re-optimize indicator parameters by account balance.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import math

@dataclass(frozen=True)
class AccountSpec:
    balance: float
    leverage: float = 500.0
    contract_size: float = 100.0
    min_lot: float = .01
    lot_step: float = .01
    reference_price: float = 4500.0
    spread: float = .35
    slippage: float = .03
    commission_per_lot: float = 0.0

@dataclass(frozen=True)
class StrategyExecutionSpec:
    stop_distance: float
    requested_risk_pct: float = .0075
    units: int = 1
    unit_a_fraction: float = .20
    max_actual_risk_pct: float = .02
    max_margin_pct: float = .25

def _floor_step(value, step): return math.floor((value+1e-12)/step)*step

def assess(account: AccountSpec, strategy: StrategyExecutionSpec) -> dict:
    desired_risk=account.balance*strategy.requested_risk_pct
    per_lot_loss=(strategy.stop_distance+account.slippage)*account.contract_size+account.commission_per_lot
    desired_lots=desired_risk/per_lot_loss if per_lot_loss else 0
    reasons=[]
    if strategy.units == 1:
        lots=max(account.min_lot,_floor_step(desired_lots,account.lot_step))
        allocations=[lots]
    else:
        # Both orders must meet minimum lot. Actual split may differ from desired
        # at small balances; do not pretend that a .2/.8 split exists at .01/.01.
        total=max(account.min_lot*2,_floor_step(desired_lots,account.lot_step))
        a=max(account.min_lot,_floor_step(total*strategy.unit_a_fraction,account.lot_step))
        b=max(account.min_lot,_floor_step(total-a,account.lot_step))
        allocations=[a,b];lots=sum(allocations)
        if abs(a/lots-strategy.unit_a_fraction)>.05: reasons.append('barbell_split_distorted_by_minimum_lot')
    actual_risk=lots*per_lot_loss;actual_risk_pct=actual_risk/account.balance
    margin=lots*account.contract_size*account.reference_price/account.leverage
    if actual_risk_pct>strategy.max_actual_risk_pct: reasons.append('actual_risk_exceeds_cap')
    if margin/account.balance>strategy.max_margin_pct: reasons.append('margin_exceeds_cap')
    if desired_lots<account.min_lot: reasons.append('requested_risk_below_minimum_lot')
    hard_reasons=[r for r in reasons if r in ('actual_risk_exceeds_cap','margin_exceeds_cap')]
    return {'account':asdict(account),'strategy':asdict(strategy),'desired_risk_usd':desired_risk,'desired_lots':desired_lots,'unit_lots':allocations,'total_lots':lots,'actual_stop_risk_usd':actual_risk,'actual_risk_pct':actual_risk_pct*100,'estimated_margin_usd':margin,'margin_pct':margin/account.balance*100,'execution_safe':not hard_reasons,'target_precision_available':desired_lots>=account.min_lot and 'barbell_split_distorted_by_minimum_lot' not in reasons,'reasons':reasons}
