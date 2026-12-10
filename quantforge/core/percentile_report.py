"""Percentile-aware performance reporting.

Dollar averages alone are misleading in a compounding system: a $98 average
loss can be 3% of a $3k account or 1% of a $10k account. This module provides
standardized per-trade, per-period, and equity-at-entry percentile reporting
so every result includes the distribution, not just the mean.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from dataclasses import dataclass


@dataclass
class PercentileStats:
    mean: float
    median: float
    p05: float  # 5th percentile (bad tail for losses)
    p95: float  # 95th percentile (good tail for wins)
    p01: float  # 1st percentile (worst)
    p99: float  # 99th percentile (best)
    min_: float
    max_: float
    std: float

    def as_dict(self) -> dict:
        return {
            'mean': round(self.mean, 4), 'median': round(self.median, 4),
            'p01': round(self.p01, 4), 'p05': round(self.p05, 4),
            'p95': round(self.p95, 4), 'p99': round(self.p99, 4),
            'min': round(self.min_, 4), 'max': round(self.max_, 4),
            'std': round(self.std, 4),
        }


def percentiles(values: np.ndarray | pd.Series | list[float]) -> PercentileStats:
    """Compute mean/median/p01/p05/p95/p99/min/max/std for a sequence of values."""
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    if len(arr) == 0:
        return PercentileStats(0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    return PercentileStats(
        mean=float(np.mean(arr)), median=float(np.median(arr)),
        p05=float(np.percentile(arr, 5)), p95=float(np.percentile(arr, 95)),
        p01=float(np.percentile(arr, 1)), p99=float(np.percentile(arr, 99)),
        min_=float(np.min(arr)), max_=float(np.max(arr)),
        std=float(np.std(arr)),
    )


def trade_percentile_report(ledger: pd.DataFrame, equity_col: str = 'equity_at_entry') -> dict:
    """Build a comprehensive per-trade report with dollar AND %-of-equity percentiles.

    ledger must contain at least: pnl, plus (if equity_col is present) the equity
    at the time of entry. If equity_at_entry is absent, falls back to dollars only.
    """
    out = {'trades': int(len(ledger))}
    if len(ledger) == 0:
        return out
    wins = ledger[ledger.pnl > 0]
    losses = ledger[ledger.pnl <= 0]
    out['win_rate'] = round(len(wins) / len(ledger) * 100, 2)
    # dollar stats
    out['pnl_dollar'] = {
        'all': percentiles(ledger.pnl).as_dict(),
        'wins': percentiles(wins.pnl).as_dict() if len(wins) else None,
        'losses': percentiles(losses.pnl).as_dict() if len(losses) else None,
    }
    # %-of-equity stats (only if equity at entry is available)
    if equity_col in ledger.columns:
        pct = ledger.pnl / ledger[equity_col] * 100
        out['pnl_pct_equity'] = {
            'all': percentiles(pct).as_dict(),
            'wins': percentiles(pct[ledger.pnl > 0]).as_dict() if len(wins) else None,
            'losses': percentiles(pct[ledger.pnl <= 0]).as_dict() if len(losses) else None,
        }
        # also per-tier if tier column exists
        if 'tier' in ledger.columns:
            out['by_tier'] = {}
            for t in sorted(ledger.tier.dropna().unique()):
                sub = ledger[ledger.tier == t]
                sw = sub[sub.pnl > 0]; sl = sub[sub.pnl <= 0]
                out['by_tier'][int(t)] = {
                    'trades': int(len(sub)),
                    'win_rate': round(len(sw)/len(sub)*100, 2) if len(sub) else 0,
                    'pnl_dollar_mean': round(float(sub.pnl.mean()), 2) if len(sub) else 0,
                    'pnl_pct_mean': round(float((sub.pnl/sub[equity_col]*100).mean()), 3) if len(sub) else 0,
                    'loss_pct_p05': round(float((sl.pnl/sl[equity_col]*100).quantile(0.05)), 3) if len(sl) else 0,
                    'loss_pct_worst': round(float((sl.pnl/sl[equity_col]*100).min()), 3) if len(sl) else 0,
                }
    # streak stats
    out['streaks'] = streak_stats(ledger)
    return out


def streak_stats(ledger: pd.DataFrame) -> dict:
    """Compute longest winning/losing streaks and worst rolling N-trade drawdowns."""
    if len(ledger) == 0:
        return {}
    is_win = (ledger.pnl > 0).values
    max_w = max_l = cur_w = cur_l = 0
    worst_run = []; cur_run = []; worst_run_pnl = 0.0
    for i, w in enumerate(is_win):
        if w: cur_w += 1; cur_l = 0
        else: cur_l += 1; cur_w = 0
        max_w = max(max_w, cur_w); max_l = max(max_l, cur_l)
    # worst run P&L (consecutive losses and the equity at start of that run)
    eq_col = 'equity_at_entry' if 'equity_at_entry' in ledger.columns else None
    cur_loss_pnl = 0.0; cur_loss_start_eq = None; worst_loss_pct = 0.0
    for i, r in ledger.iterrows():
        if r.pnl <= 0:
            if cur_loss_start_eq is None:
                cur_loss_start_eq = r[eq_col] if eq_col else None
            cur_loss_pnl += r.pnl
        else:
            if cur_loss_start_eq is not None and cur_loss_pnl < 0:
                pct = -cur_loss_pnl / cur_loss_start_eq * 100 if cur_loss_start_eq else 0
                if pct > worst_loss_pct: worst_loss_pct = pct
            cur_loss_pnl = 0.0; cur_loss_start_eq = None
    if cur_loss_start_eq is not None and cur_loss_pnl < 0:
        pct = -cur_loss_pnl / cur_loss_start_eq * 100 if cur_loss_start_eq else 0
        if pct > worst_loss_pct: worst_loss_pct = pct
    # rolling N-trade windows
    worst_rolls = {}
    for n in [5, 10, 20]:
        if len(ledger) >= n:
            roll = ledger.pnl.rolling(n).sum()
            worst = float(roll.min())
            if eq_col:
                # find the starting equity for that window
                idx = roll.idxmin()
                start_eq = float(ledger.loc[max(0, idx-n+1), eq_col]) if pd.notna(idx) else 0
                worst_rolls[n] = {'pnl': round(worst, 2), 'pct_of_start_eq': round(worst/start_eq*100, 2) if start_eq else None}
            else:
                worst_rolls[n] = {'pnl': round(worst, 2)}
    return {
        'longest_win_streak': int(max_w),
        'longest_loss_streak': int(max_l),
        'worst_consecutive_loss_pct': round(worst_loss_pct, 2),
        'worst_rolling_windows': worst_rolls,
    }


def format_percentile_block(name: str, stats: dict) -> str:
    """Pretty-print a percentile stats dict."""
    lines = [f"  {name}:"]
    lines.append(f"    mean={stats['mean']:+.4f}  median={stats['median']:+.4f}  std={stats['std']:.4f}")
    lines.append(f"    min={stats['min']:+.4f}  p01={stats['p01']:+.4f}  p05={stats['p05']:+.4f}  p95={stats['p95']:+.4f}  p99={stats['p99']:+.4f}  max={stats['max']:+.4f}")
    return "\n".join(lines)
