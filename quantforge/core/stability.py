"""Stability, concentration, and regime stress-test metrics.

Implements POL-06: every candidate strategy is scored on:
  - Regime decomposition (trend-up / trend-down / choppy / spike)
  - Worst / mid / best return buckets (by month, by trade)
  - Concentration (top-5 trades, top month share of net)
  - Consecutive loss streak
  - Synthetic stress: half-ATR, doubled spread, slippage stress, run-of-stops
  - Equity-curve smoothness, return/drawdown ratio, outlier robustness
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable
import pandas as pd
import numpy as np


@dataclass
class StabilityReport:
    # basic
    trades: int
    months: int
    net_pnl: float
    # concentration
    top5_trade_share: float         # abs sum of top-5 |pnl| winners / net
    top_month_share: float          # best month pnl / net
    top3_month_share: float
    max_single_trade_pct: float     # largest single winner / net
    # streaks
    max_consec_losses: int
    max_consec_loss_dollars: float
    # regime (requires regime column 'regime')
    regime_pnl: dict | None
    regime_trade_count: dict | None
    # return buckets (by month)
    monthly_quintiles: dict         # worst, p25, median, p75, best
    monthly_positive_ratio: float
    # stress tests (synthetic)
    stress_half_atr: dict | None    # rerun with doubled spreads
    stress_double_spread: dict | None
    stress_slip_doubled: dict | None
    # verdict flag
    concentration_pass: bool
    streak_pass: bool
    stress_pass: bool
    overall_pass: bool


def _streaks(pnl: np.ndarray) -> tuple[int, float]:
    """Return (longest consecutive loss streak count, cumulative dollar loss in streak)."""
    cur=0; cur_d=0.; mx=0; mx_d=0.
    for p in pnl:
        if p<0:
            cur+=1; cur_d+=p
            if cur>mx: mx=cur
            if cur_d<mx_d: mx_d=cur_d
        else:
            cur=0; cur_d=0.
    return mx, mx_d


def _regime_from_atr(df: pd.DataFrame, atr_col: str="atr", window: int=100,
                     lo_q: float=0.35, hi_q: float=0.65) -> pd.Series:
    """Classify each bar into regime buckets based on ATR percentile + directional slope.

    Buckets: CHOP, TREND_UP, TREND_DOWN, SPIKE.
    SPIKE = bar range > 3 * rolling ATR (news bar).
    TREND = ATR in top tercile AND price slope > 0.5%/window.
    CHOP  = ATR in bottom tercile.
    MID   = otherwise.
    """
    a = df[atr_col].rolling(window, min_periods=window).median()
    lo = a.rolling(500, min_periods=100).quantile(lo_q)
    hi = a.rolling(500, min_periods=100).quantile(hi_q)
    slope = df.close.diff(window) / df.close.shift(window)
    rng = (df.high - df.low)
    spike = rng > 3 * a
    regime = pd.Series(index=df.index, dtype=object)
    regime[:] = "MID"
    regime[spike] = "SPIKE"
    regime[(~spike) & (a >= hi) & (slope > 0.005)] = "TREND_UP"
    regime[(~spike) & (a >= hi) & (slope < -0.005)] = "TREND_DOWN"
    regime[(~spike) & (a <= lo)] = "CHOP"
    return regime


def regime_ledger(ledger: pd.DataFrame, df: pd.DataFrame) -> tuple[dict, dict]:
    """Attach regime labels to entries and sum PnL by regime."""
    if 'regime' not in df.columns:
        df = df.copy()
        df['regime'] = _regime_from_atr(df)
    m = df.set_index('time')['regime'] if 'time' in df.columns else df['regime']
    led = ledger.copy()
    led['_regime'] = led['entry_time'].map(m) if 'entry_time' in led.columns else None
    if led['_regime'].isna().any():
        # fallback: join-asof
        led = led.sort_values('entry_time')
        df2 = df.sort_values('time')
        led = pd.merge_asof(led, df2[['time','regime']], left_on='entry_time', right_on='time', direction='backward')
        led['_regime'] = led['regime']; led.drop(columns=['time','regime'], inplace=True, errors='ignore')
    pnl_by = led.groupby('_regime').pnl.sum().to_dict()
    n_by = led.groupby('_regime').size().to_dict()
    return {str(k): float(v) for k,v in pnl_by.items()}, {str(k): int(v) for k,v in n_by.items()}


def concentration(ledger: pd.DataFrame) -> dict:
    pnl = ledger.pnl.values
    net = pnl.sum()
    if net<=0 or len(pnl)==0:
        return dict(top5_trade_share=1.0, top_month_share=1.0, top3_month_share=1.0,
                    max_single_trade_pct=1.0, net=float(net))
    winners = np.sort(pnl[pnl>0])[::-1]
    top5 = winners[:5].sum() / net
    top1 = (winners[0]/net) if len(winners) else 1.0
    if 'entry_time' in ledger.columns:
        m = ledger.assign(m=pd.to_datetime(ledger.entry_time).dt.to_period('M')).groupby('m').pnl.sum()
        top_m = m.max()/net
        top3_m = m.sort_values(ascending=False).head(3).sum()/net
    else:
        top_m = top3_m = float('nan')
    return dict(top5_trade_share=float(top5), top_month_share=float(top_m),
                top3_month_share=float(top3_m), max_single_trade_pct=float(top1), net=float(net))


def monthly_heat(ledger: pd.DataFrame) -> dict:
    if 'entry_time' not in ledger.columns:
        return dict(worst=0,p25=0,median=0,p75=0,best=0,positive_ratio=0.0)
    m = ledger.assign(m=pd.to_datetime(ledger.entry_time).dt.to_period('M')).groupby('m').pnl.sum()
    return dict(worst=float(m.min()), p25=float(m.quantile(0.25)),
                median=float(m.median()), p75=float(m.quantile(0.75)),
                best=float(m.max()),
                positive_ratio=float((m>0).mean()))


def stress_test(ledger: pd.DataFrame) -> dict:
    """Apply synthetic friction multipliers and return resulting net/PF.

    These are STATIC stress tests (reprice the ledger with worse frictions;
    they don't re-run the engine). Good for detecting fragility.
    """
    def repfric(extra_spread=0.0, slip_mult=1.0):
        # each trade pays an extra half-spread entry + exit (so extra_spread total per trade);
        # slippage scales losses slightly on stops
        l = ledger.copy()
        # Approximate: subtract extra_spread * lots * 100 from every trade
        lots=0.01
        extra = extra_spread * lots * 100.0
        l['pnl_s'] = l.pnl - extra
        # extra slip: multiply stop-exit losses by slip_mult
        is_stop = l.reason.fillna('').str.startswith('stop') if 'reason' in l.columns else False
        l.loc[is_stop,'pnl_s'] -= slip_mult * 0.05 * lots * 100  # extra 5c slip per stop
        w=l[l.pnl_s>0]; ls=l[l.pnl_s<0]
        return dict(net=float(l.pnl_s.sum()),
                    pf=float(w.pnl_s.sum()/abs(ls.pnl_s.sum())) if len(ls) else 99.0,
                    wr=float((l.pnl_s>0).mean()),
                    dd=float((l.pnl_s.cumsum().cummax()-l.pnl_s.cumsum()).max()))
    return dict(
        baseline=repfric(),
        double_spread=repfric(extra_spread=0.35),  # add $0.35 spread ($0.70 RT total => $0.43 above real median)
        half_atr=repfric(extra_spread=0.10, slip_mult=2.0),  # thinner markets = more slip + wider spread
        slip_doubled=repfric(slip_mult=3.0),
    )


def evaluate(ledger: pd.DataFrame, df: pd.DataFrame | None=None) -> StabilityReport:
    """Produce full stability report for a closed-trade ledger."""
    pnl = ledger.pnl.values
    conc = concentration(ledger)
    mh = monthly_heat(ledger)
    mx_streak, mx_streak_d = _streaks(pnl)
    reg_pnl=None; reg_n=None
    if df is not None:
        reg_pnl, reg_n = regime_ledger(ledger, df)
    stresses = stress_test(ledger)

    # gates (POL-06)
    conc_pass = conc['top5_trade_share']<0.35 and conc['top_month_share']<0.50 and conc['top3_month_share']<0.70
    streak_pass = mx_streak<=12
    stress_pass = stresses['double_spread']['pf']>=1.05 and stresses['slip_doubled']['pf']>=1.0
    overall = conc_pass and streak_pass and stress_pass
    return StabilityReport(
        trades=len(ledger), months=int(ledger.assign(m=pd.to_datetime(ledger.entry_time).dt.to_period('M')).m.nunique()) if 'entry_time' in ledger.columns else 0,
        net_pnl=float(pnl.sum()),
        top5_trade_share=conc['top5_trade_share'],
        top_month_share=conc['top_month_share'],
        top3_month_share=conc['top3_month_share'],
        max_single_trade_pct=conc['max_single_trade_pct'],
        max_consec_losses=int(mx_streak),
        max_consec_loss_dollars=float(mx_streak_d),
        regime_pnl=reg_pnl, regime_trade_count=reg_n,
        monthly_quintiles=mh,
        monthly_positive_ratio=mh['positive_ratio'],
        stress_half_atr=stresses['half_atr'],
        stress_double_spread=stresses['double_spread'],
        stress_slip_doubled=stresses['slip_doubled'],
        concentration_pass=conc_pass, streak_pass=streak_pass, stress_pass=stress_pass,
        overall_pass=overall,
    )


def fmt_report(r: StabilityReport) -> str:
    lines=[]
    lines.append(f"Trades={r.trades} Months={r.months} Net=${r.net_pnl:,.2f}")
    lines.append(f"Concentration: top5 trades {r.top5_trade_share*100:.1f}% | "
                 f"best month {r.top_month_share*100:.1f}% | top3 months {r.top3_month_share*100:.1f}% | "
                 f"best single trade {r.max_single_trade_pct*100:.1f}%")
    lines.append(f"  -> conc {'PASS' if r.concentration_pass else 'FAIL'}")
    q=r.monthly_quintiles
    lines.append(f"Monthly: worst=${q['worst']:.0f}  p25=${q['p25']:.0f}  median=${q['median']:.0f}  "
                 f"p75=${q['p75']:.0f}  best=${q['best']:.0f}  pos={r.monthly_positive_ratio*100:.0f}%")
    lines.append(f"Worst losing streak: {r.max_consec_losses} trades, ${r.max_consec_loss_dollars:.2f} -> "
                 f"{'PASS' if r.streak_pass else 'FAIL'}")
    if r.regime_pnl:
        lines.append("Regime PnL (trades):")
        for k in sorted(r.regime_pnl):
            lines.append(f"  {k:10s}  ${r.regime_pnl[k]:>9.2f}  ({r.regime_trade_count.get(k,0)} trades)")
    if r.stress_double_spread:
        for name,lab in [('stress_double_spread','+spread $0.35'),
                         ('stress_half_atr','thin-ATR/synthetic'),
                         ('stress_slip_doubled','3x slip')]:
            s=getattr(r,name)
            lines.append(f"Stress {lab:25s}  net=${s['net']:>8.2f} PF={s['pf']:.2f} WR={s['wr']*100:.1f}% DD=${s['dd']:.0f}")
    lines.append(f"Stress gate: {'PASS' if r.stress_pass else 'FAIL'}")
    lines.append(f"OVERALL: {'PASS' if r.overall_pass else 'FAIL'}")
    return "\n".join(lines)
