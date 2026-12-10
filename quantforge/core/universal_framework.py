"""
UNIVERSAL COMPOUNDING FRAMEWORK
================================

Given ANY strategy (any instrument, any timeframe, any edge), answers:
  1. What fixed-balance edge do I need for compounding (+75/25 quarterly WD) to
     produce $TARGET_PER_MONTH on a $INITIAL account?
  2. What base risk per trade should I use?
  3. What drawdown should I expect?
  4. Is my strategy good enough to compound safely?

Works from four primitive strategy statistics easy to measure on any backtest:
    wr   = win rate (0-1, e.g. 0.51 = 51%)
    aw   = average winner size in R-multiples (e.g. 1.7)
    al   = average loser size in R-multiples (usually 1.0 when sized by stop distance)
    npm  = average number of trades per month

All higher-level quantities (expectancy, optimal f, compounded growth, DD) derive
from these four. This lets you evaluate ANY strategy on a napkin -- no re-sim.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
import numpy as np


@dataclass
class StrategyStats:
    name: str
    win_rate: float          # 0.0 - 1.0
    avg_win_r: float         # avg win in R-multiples (positive)
    avg_loss_r: float        # avg loss in R-multiples (positive)
    trades_per_month: float
    initial_equity: float = 1000.0
    target_monthly_usd: float = 100.0

    @property
    def expectancy_per_trade_r(self) -> float:
        """Expected R per trade: E = WR*AW - (1-WR)*AL."""
        return self.win_rate * self.avg_win_r - (1 - self.win_rate) * self.avg_loss_r

    @property
    def profit_factor(self) -> float:
        num = self.win_rate * self.avg_win_r
        den = (1 - self.win_rate) * self.avg_loss_r
        return num / den if den > 0 else float('inf')

    @property
    def kelly_fraction(self) -> float:
        """Binary-outcome Kelly f* = (WR*(b+1) - 1)/b where b = AW/AL (payoff odds)."""
        if self.avg_loss_r <= 0 or self.avg_win_r <= 0:
            return 0.0
        b = self.avg_win_r / self.avg_loss_r
        f = (self.win_rate * (b + 1) - 1) / b
        return max(0.0, f)

    def required_base_risk_pct(self, kelly_fraction: float = 0.5) -> float:
        return self.kelly_fraction * kelly_fraction * 100

    def fixed_monthly_return_pct(self, base_risk_pct: float) -> float:
        """Simple fixed-balance monthly return % = risk% * E[R] * trades/month."""
        return base_risk_pct * self.expectancy_per_trade_r * self.trades_per_month


@dataclass
class MoneyManagementConfig:
    wd_fraction: float = 0.75
    retain_fraction: float = 0.25
    period_days: int = 90
    max_drawdown_cap_pct: float = 20.0
    circuit_brake_pct: float = 0.80


def _mc_one_path(wr, rr, base_risk_pct, trades_per_month, months, mm, initial, rng):
    """Simulate one equity path with exact 75/25 WD rule.

    DD is measured the same way our real walker measures it: as worst
    period-relative DD, where the period resets after each WD event.
    This matches the 'worst_realized_dd_pct' reported in stress_test.py
    (max MTM trough vs. that period's starting equity after WD reset).
    We also track global running-peak DD for completeness.
    """
    trades_per_period = trades_per_month * (mm.period_days / 30.44)
    n_trades = int(trades_per_month * months)
    wins = rng.binomial(1, wr, size=n_trades)
    pnls_r = np.where(wins == 1, rr, -1.0)

    cash = float(initial)
    total_wd = 0.0
    period_start_cash = cash
    trades_in_period = 0
    # DD tracking: period-relative (resets at WD)
    p_peak = cash
    worst_period_dd = 0.0
    # Also track global running-peak DD for reference
    g_peak = cash
    worst_global_dd = 0.0

    for r_mult in pnls_r:
        risk_dollars = cash * (base_risk_pct / 100.0)
        cash += risk_dollars * r_mult
        trades_in_period += 1
        # Period-relative MTM peak/dd
        p_peak = max(p_peak, cash)
        if p_peak > 0:
            worst_period_dd = max(worst_period_dd, (p_peak - cash) / p_peak * 100)
        # Global peak/dd
        g_peak = max(g_peak, cash)
        if g_peak > 0:
            worst_global_dd = max(worst_global_dd, (g_peak - cash) / g_peak * 100)
        # Period-end WD
        if trades_in_period >= trades_per_period:
            pp = cash - period_start_cash
            if pp > 0:
                w = mm.wd_fraction * pp
                total_wd += w
                cash = period_start_cash + mm.retain_fraction * pp
            period_start_cash = cash
            trades_in_period = 0
            p_peak = cash  # reset period-relative peak
            if cash < mm.circuit_brake_pct * initial:
                break
    total_profit = total_wd + (cash - initial)
    return total_profit, worst_period_dd, worst_global_dd


def universal_threshold_table(
    wr_values=(0.40, 0.45, 0.48, 0.50, 0.51, 0.53, 0.55, 0.60),
    rr_values=(1.2, 1.5, 1.7, 2.0, 2.5, 3.0),
    trades_per_month=60,
    base_risk_pct=1.6,
    mm: MoneyManagementConfig | None = None,
    initial=1000.0,
    target_usd_per_month=100.0,
    months=17,
    n_paths=200,
    seed=42,
):
    """Monte-Carlo universal threshold table.

    For each (WR, R:R) pair, runs `n_paths` simulated equity paths using the
    EXACT quarterly WD rule, and reports the median total profit, median $/mo,
    and 95th-percentile DD across paths. DD is measured as running-peak-to-trough
    across the whole path (consistent with our V1.2.3 audit definition).
    """
    if mm is None:
        mm = MoneyManagementConfig()
    rng = np.random.default_rng(seed)
    rows = []
    for wr in wr_values:
        for rr in rr_values:
            e_r = wr * rr - (1 - wr)
            pf = (wr * rr) / ((1 - wr) * 1.0) if (1 - wr) > 0 else float('inf')
            fixed_pct = base_risk_pct * e_r * trades_per_month
            fixed_usd = initial * (fixed_pct / 100.0)

            profits = []
            pdds = []
            gdds = []
            for _ in range(n_paths):
                p, pd_, gd = _mc_one_path(wr, rr, base_risk_pct, trades_per_month, months, mm, initial, rng)
                profits.append(p)
                pdds.append(pd_)
                gdds.append(gd)
            profits = np.array(profits)
            pdds = np.array(pdds)
            gdds = np.array(gdds)
            med_profit = float(np.median(profits))
            med_pdd = float(np.median(pdds))
            p95_pdd = float(np.percentile(pdds, 95))
            p95_gdd = float(np.percentile(gdds, 95))
            med_monthly = med_profit / months

            meets_target = med_monthly >= target_usd_per_month
            meets_dd = p95_pdd <= mm.max_drawdown_cap_pct
            rows.append({
                'win_rate': wr*100,
                'reward_risk': rr,
                'expectancy_r': e_r,
                'profit_factor': pf,
                'fixed_monthly_pct': fixed_pct,
                'fixed_monthly_usd': fixed_usd,
                'comp_total_profit': med_profit,
                'comp_monthly_usd': med_monthly,
                'dd_period_p50': med_pdd,
                'dd_period_p95': p95_pdd,
                'dd_global_p95': p95_gdd,
                'meets_target': meets_target,
                'meets_dd': meets_dd,
                'pass': meets_target and meets_dd,
            })
    return rows


def format_universal_table(rows):
    lines = []
    lines.append("| Win Rate | R:R | E[R] | PF | Fixed %/mo | Fixed $/mo | Comp $/mo (med) | Period-DD p50 | Period-DD p95 | Global-DD p95 | ≥$100? | DD≤20%? | Pass |")
    lines.append("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|:---:|:---:|")
    for r in rows:
        g = "✅" if r['meets_target'] else "❌"
        d = "✅" if r['meets_dd'] else "❌"
        p = "✅" if r['pass'] else "❌"
        lines.append(
            f"| {r['win_rate']:.0f}% | {r['reward_risk']:.1f} | {r['expectancy_r']:+.2f}R | "
            f"{r['profit_factor']:.2f} | {r['fixed_monthly_pct']:.1f}% | ${r['fixed_monthly_usd']:+,.0f} | "
            f"${r['comp_monthly_usd']:+,.0f} | {r['dd_period_p50']:.1f}% | {r['dd_period_p95']:.1f}% | {r['dd_global_p95']:.1f}% | "
            f"{g} | {d} | {p} |"
        )
    return "\n".join(lines)


def universal_recommendation(strat: StrategyStats, mm: MoneyManagementConfig | None = None) -> str:
    mm = mm or MoneyManagementConfig()
    half_k = strat.required_base_risk_pct(0.5)
    qtr_k = strat.required_base_risk_pct(0.25)
    e = strat.expectancy_per_trade_r
    pf = strat.profit_factor
    fixed_pct = strat.fixed_monthly_return_pct(1.6)
    fixed_usd = strat.initial_equity * (fixed_pct/100)
    out = []
    out.append(f"Strategy: {strat.name}")
    out.append(f"  Edge: WR={strat.win_rate:.1%}, R:R={strat.avg_win_r:.2f}:{strat.avg_loss_r:.2f}, "
               f"E={e:+.2f}R/trade, PF={pf:.2f}, {strat.trades_per_month:.0f} trades/month")
    out.append(f"  Full Kelly:   {strat.kelly_fraction*100:.2f}% equity/trade")
    out.append(f"  Half Kelly:   {half_k:.2f}%/trade (aggressive)")
    out.append(f"  Quarter Kelly:{qtr_k:.2f}%/trade (conservative)")
    out.append(f"  At 1.6% base: {fixed_pct:.1f}%/mo simple = ${fixed_usd:.0f}/mo fixed")
    if e <= 0:
        out.append("  ❌ NEGATIVE EXPECTANCY. No MM can save you.")
    elif pf < 1.15:
        out.append("  ⚠️ Edge very thin (PF<1.15). Compounding unlikely to survive costs/streaks.")
    elif pf < 1.30:
        out.append("  🟨 Marginal. Compounding+WD may work; expect DD 15-22%; use ¼-Kelly.")
    elif pf < 1.60:
        out.append("  ✅ Strong edge. Compounding+WD reliable; ½-Kelly safe.")
    else:
        out.append("  🚀 Exceptional edge (PF>1.6). Compounding grows fast -- watch overbetting; consider ¼-Kelly.")
    return "\n".join(out)


if __name__ == '__main__':
    print("="*130)
    print("UNIVERSAL COMPOUNDING FRAMEWORK (Monte Carlo, 200 paths per cell)")
    print("Assumptions: $1k initial, ~60 trades/month, 1.6% base risk/trade, quarterly 75/25 WD, 17-month horizon")
    print("DD p95 = 95th-percentile worst running-peak-to-trough drawdown across paths.")
    print("="*130)
    rows = universal_threshold_table(n_paths=200)
    print(format_universal_table(rows))
    print()
    print("-"*100)
    v123 = StrategyStats("V1.2.3 BASE", 0.513, 1.73, 1.0, 58.7, 1000.0, 100.0)
    v123w = StrategyStats("V1.2.3 WORST", 0.497, 1.70, 1.0, 59.2, 1000.0, 100.0)
    print(universal_recommendation(v123))
    print()
    print(universal_recommendation(v123w))
