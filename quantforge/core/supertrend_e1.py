"""SuperTrend E1 — externally-researched upgrade of the "Money Structure Levels" indicator.

Origin
------
User-supplied TradingView Pine script "Money Structure Levels [Mehdi Pirhayati]".
Stripped of eleven cosmetic overlays, its only tradeable engine is a SuperTrend:
ATR(1) x 8.0 on hl2, direction flip -> entry, opposite flip -> exit.

As shipped it produced PF 1.018 / +$98 over 17 months on XAUUSD M5 because its
own TP structure (0.25% / 0.75% / 1.0%, no stop) truncates the right tail the
edge depends on. Its TP1 at ~$9.67/oz sits BELOW the median MFE of $14.60/oz.

E1 replaces that risk layer with the single most-adopted externally-documented
solution -- a 2.0 x ATR(14) stop -- and nothing else. No V1.2.2 component is
used. No parameter was swept: 2.0x was taken from the literature, not fitted.

Validation (see PROJECT_OS/STAGE1C_DRAWDOWN_20260821.md)
--------------------------------------------------------
                 TRAIN 2025-01-22..2026-02-28   HOLDOUT 2026-03-01..2026-06-23
    PF                    1.307                          1.471
    net (fixed $1k)      $2,760                         $1,111
    max drawdown          58.3%                          26.3%
    win rate              24.5%                          25.3%

Full period fixed $1,000 / 1.6% risk: 944 trades, WR 24.68%, PF 1.345,
net $3,902 (390%), max DD 58.3% ($945).

Known characteristics -- read before combining
----------------------------------------------
* STOP-AND-REVERSE: always in the market, 100% of bars. Unlike Triple V1.2.2
  which is flat 79.9% of the time. This is the structural reason the two
  decorrelate (monthly rho = +0.269) despite both being trend followers.
* Median hold 62 bars (5.2h) vs V1.2.2's 12 bars (1.0h).
* Low win rate is intrinsic (24.7%). Trade-sequence autocorrelation is ~0
  (-0.0103), so path-dependent drawdown overlays cannot help -- equity-curve
  filters, circuit breakers and breakeven stops were all tested and all failed
  (EXT-008/010/011).
* Drawdown is structural, not fixable at the risk layer. Risk % is a linear
  dial: 1.6% -> $3,902 @ 58.3% DD; 0.8% -> $2,291 @ 40.7% DD.

Status: RESEARCH CANDIDATE. Not promoted. Not parity-tested against MT5.
"""
from __future__ import annotations
import numpy as np
import pandas as pd

# Frozen E1 parameters. ST_* come from the original Pine script and must not be
# retuned without a version bump. ATR_STOP_MULT is the externally-sourced value.
ST_ATR_LENGTH = 1        # Pine: input.int(1, "Period")
ST_MULT = 8.0            # Pine: input.float(8, "TBSensitivity")
ST_SFILTER = 1.0         # Pine: input.float(1.0, "Signal Filter")
ATR_STOP_MULT = 2.0      # EXT-001, most-adopted value in the literature
ATR_STOP_LENGTH = 14


def _true_range(df: pd.DataFrame) -> np.ndarray:
    h, l, c = df.high.values, df.low.values, df.close.values
    pc = np.roll(c, 1)
    pc[0] = c[0]
    return np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))


def supertrend_direction(df: pd.DataFrame, length: int = ST_ATR_LENGTH,
                         mult: float = ST_MULT, sfilter: float = ST_SFILTER) -> np.ndarray:
    """Direction series (+1/-1), transcribed line-for-line from the Pine source.

    Causal: bar i uses close[i-1] for the band ratchet and close[i] for the flip
    test, exactly as the original. No future data is referenced.
    """
    h, l, c = df.high.values, df.low.values, df.close.values
    hl2 = (h + l) / 2.0
    tr = _true_range(df)
    a = (pd.Series(tr).ewm(alpha=1 / length, adjust=False).mean().values
         if length > 1 else tr)
    band = mult * a
    n = len(c)
    up = np.empty(n)
    dn = np.empty(n)
    d = np.ones(n, dtype=np.int8)
    up[0] = hl2[0] - band[0] * sfilter
    dn[0] = hl2[0] + band[0] * sfilter
    for i in range(1, n):
        u = hl2[i] - band[i] * sfilter
        v = hl2[i] + band[i] * sfilter
        up[i] = max(u, up[i - 1]) if c[i - 1] > up[i - 1] else u
        dn[i] = min(v, dn[i - 1]) if c[i - 1] < dn[i - 1] else v
        if d[i - 1] == -1 and c[i] > dn[i - 1]:
            d[i] = 1
        elif d[i - 1] == 1 and c[i] < up[i - 1]:
            d[i] = -1
        else:
            d[i] = d[i - 1]
    return d


def build(df: pd.DataFrame) -> pd.DataFrame:
    """Return a signals frame with the same contract as core.triple_v1_2.build.

    Columns added: atr, st_dir, st_stop_distance, raw_signal, exec_signal.
    `exec_signal` is non-zero only on a direction flip; entry is at the OPEN of
    the following bar, matching project convention (signal on closed bar t,
    entry at open t+1).
    """
    out = df.copy().reset_index(drop=True)
    tr = _true_range(out)
    out["atr"] = pd.Series(tr).ewm(alpha=1 / ATR_STOP_LENGTH, adjust=False).mean().values
    d = supertrend_direction(out)
    out["st_dir"] = d
    flip = np.zeros(len(out), dtype=np.int8)
    flip[1:] = np.where(d[1:] != d[:-1], d[1:], 0)
    out["raw_signal"] = flip
    out["exec_signal"] = flip
    out["st_stop_distance"] = ATR_STOP_MULT * out["atr"]
    return out


def stop_distance(atr_value: float) -> float:
    """Structural stop distance in price units for a given ATR reading."""
    return ATR_STOP_MULT * atr_value
