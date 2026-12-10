from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class RiskConfig:
    initial_equity: float = 10_000.0
    risk_pct: float = 0.005
    max_drawdown_pct: float = 0.15
    daily_loss_pct: float = 0.03
    max_lots: float = 2.0
    contract_size: float = 100.0
    min_lot: float = 0.01
    lot_step: float = 0.01

class RiskGovernor:
    def __init__(self, cfg: RiskConfig):
        self.cfg, self.peak, self.day_start, self.halted = cfg, cfg.initial_equity, cfg.initial_equity, False
    def new_day(self, equity: float): self.day_start = equity
    def check(self, equity: float) -> tuple[bool, str]:
        self.peak = max(self.peak, equity)
        dd = (self.peak-equity)/self.peak if self.peak else 1
        daily = (self.day_start-equity)/self.day_start if self.day_start else 1
        if dd >= self.cfg.max_drawdown_pct: self.halted=True; return False, "max_drawdown"
        if daily >= self.cfg.daily_loss_pct: return False, "daily_loss"
        return not self.halted, "ok"
    def lots(self, equity: float, stop_distance: float) -> float:
        if stop_distance <= 0 or equity <= 0: return 0.0
        raw = equity * self.cfg.risk_pct / (stop_distance * self.cfg.contract_size)
        raw = min(raw, self.cfg.max_lots)
        stepped = int(raw / self.cfg.lot_step) * self.cfg.lot_step
        return round(stepped, 4) if stepped >= self.cfg.min_lot else 0.0
