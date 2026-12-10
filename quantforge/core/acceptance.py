"""Balanced statistical acceptance profiles for QuantForge candidates.

Profiles are decision gates, not return promises. All returns are net of declared
costs and must be reproduced on chronological holdout data.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class AcceptanceProfile:
    name: str
    min_win_rate: float
    target_win_rate: float
    min_profit_factor: float
    min_expectancy_r: float
    min_tpm: float
    max_tpm: float
    max_drawdown_pct: float
    target_monthly_net_pct: float
    min_holdout_monthly_pct: float
    min_holdout_pf: float
    min_closed_trades: int
    min_walk_forward_pass_rate: float
    require_2x_cost_positive: bool = True
    max_3x_cost_drawdown_pct: float = 20.0

PROFILES = {
    # Default for the user's stated objective: enough frequency, 50%+ preferred,
    # but permits profitable runner systems with a lower non-structural WR.
    "balanced_intraday": AcceptanceProfile("Balanced intraday", .45, .52, 1.35, .15, 22, 75, 15., 10., 5., 1.20, 300, .60),
    "trend_runner": AcceptanceProfile("Trend runner", .42, .48, 1.40, .18, 18, 65, 15., 10., 5., 1.20, 250, .60),
    "scalp": AcceptanceProfile("Scalp", .55, .60, 1.25, .10, 30, 90, 12., 10., 5., 1.15, 400, .65),
    "swing": AcceptanceProfile("Swing/catch", .40, .45, 1.45, .20, 6, 30, 15., 10., 5., 1.25, 150, .60),
}

def evaluate(metrics: dict, profile_name="balanced_intraday") -> dict:
    p=PROFILES[profile_name]
    wr=float(metrics.get("win_rate",0)); pf=float(metrics.get("profit_factor") or 0); exp=float(metrics.get("expectancy_r",metrics.get("avg_r",0)))
    tpm=float(metrics.get("tpm",0)); dd=float(metrics.get("max_drawdown_pct",999)); monthly=float(metrics.get("monthly_net_pct",metrics.get("monthly_pct",metrics.get("return_pct",0))))
    checks={
        "win_rate_floor": wr>=p.min_win_rate,
        "profit_factor": pf>=p.min_profit_factor,
        "expectancy": exp>=p.min_expectancy_r,
        "frequency": p.min_tpm<=tpm<=p.max_tpm,
        "drawdown": dd<=p.max_drawdown_pct,
        "net_monthly_target": monthly>=p.target_monthly_net_pct,
        "sample_size": int(metrics.get("trades",0))>=p.min_closed_trades,
        "holdout_monthly": float(metrics.get("holdout_monthly_pct",-999))>=p.min_holdout_monthly_pct,
        "holdout_pf": float(metrics.get("holdout_pf",0))>=p.min_holdout_pf,
        "walk_forward": float(metrics.get("walk_forward_pass_rate",0))>=p.min_walk_forward_pass_rate,
        "cost_2x": bool(metrics.get("cost_2x_positive",False)),
        "cost_3x_drawdown": float(metrics.get("cost_3x_drawdown_pct",999))<=p.max_3x_cost_drawdown_pct,
    }
    core=(checks['profit_factor'] and checks['expectancy'] and checks['drawdown'] and checks['sample_size'] and checks['holdout_monthly'] and checks['holdout_pf'] and checks['walk_forward'] and checks['cost_2x'])
    verdict="PROMOTE_TO_PAPER_DEMO" if core and all(checks.values()) else "RESEARCH_ONLY"
    return {"profile":asdict(p),"checks":checks,"pass_count":sum(checks.values()),"total_checks":len(checks),"verdict":verdict,"note":"A pass authorizes paper-demo evaluation only; it never guarantees future returns."}
