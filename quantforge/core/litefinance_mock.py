"""LiteFinance-oriented paper execution assumptions.

Derived from the supplied TradingView live-mock concept and MT5 exported spread
fields. This is a configurable simulation profile, not a broker guarantee.
"""
from __future__ import annotations
from dataclasses import dataclass
import pandas as pd
from .execution_lab import CostModel

@dataclass(frozen=True)
class LiteFinanceMockProfile:
    # The Pine mock stated 35 points = $0.35, therefore the initial point-size
    # assumption is .01. It must be replaced with actual SYMBOL_POINT metadata
    # when available.
    assumed_point_size: float = .01
    entry_delay_bars: int = 1
    base_spread_points: float = 35.0
    base_slippage_points: float = 3.0
    # Terminal specification captured 2026-08-08: $5 per lot *per deal*.
    # ExecutionLab charges its commission field when closed quantities realize,
    # so costs() converts this to a $10/lot round-turn equivalent.
    commission_per_deal_per_lot: float = 5.0
    # Public LiteFinance XAUUSD listing consulted 2026-08-08 states 100 oz,
    # min/step .01 and 1:500; terminal evidence now confirms those constraints.
    contract_size: float = 100.0
    min_lot: float = 0.01
    lot_step: float = 0.01
    leverage: float = 500.0
    # API audit 2026-08-08, XAUUSD_o: point/tick .01, tick value $1/lot,
    # point-mode financing, server UTC+3 with Wednesday triple rollover.
    tick_size: float = .01
    tick_value_per_lot: float = 1.0
    swap_long_points_per_lot: float = -89.136
    swap_short_points_per_lot: float = 3.45
    server_utc_offset_hours: int = 3
    account_type: str = "LiteFinance MT5 Demo Hedge"
    event_spread_multiplier: float = 2.0
    severe_spread_multiplier: float = 3.0

    def costs(self, multiplier: float = 1.0) -> CostModel:
        return CostModel(
            spread=self.base_spread_points*self.assumed_point_size*multiplier,
            slippage=self.base_slippage_points*self.assumed_point_size*multiplier,
            commission_per_lot=2*self.commission_per_deal_per_lot*multiplier,
            contract_size=self.contract_size,
            point_size=self.assumed_point_size,
            tick_size=self.tick_size,
            tick_value_per_lot=self.tick_value_per_lot,
            swap_long_points_per_lot=self.swap_long_points_per_lot,
            swap_short_points_per_lot=self.swap_short_points_per_lot,
            server_utc_offset_hours=self.server_utc_offset_hours,
        )

def spread_summary(df: pd.DataFrame, point_size: float=.01) -> dict:
    if 'spread' not in df:
        return {'available':False}
    s=df['spread'].dropna().astype(float)
    return {'available':True,'point_size_assumption':point_size,'median_points':float(s.median()),'p90_points':float(s.quantile(.90)),'p99_points':float(s.quantile(.99)),'median_price_spread':float(s.median()*point_size),'p90_price_spread':float(s.quantile(.90)*point_size),'p99_price_spread':float(s.quantile(.99)*point_size)}
