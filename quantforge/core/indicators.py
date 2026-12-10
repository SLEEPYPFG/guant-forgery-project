"""Canonical technical indicators shared across Python and (as a spec) MQ5.

These are STRICTLY causal: each indicator at row i uses only information from
rows [0..i]. Signal builders may additionally shift by -1 when deciding on the
just-closed bar j for entry at j+1 open.

All indicators return pd.Series aligned to the input frame's index.
"""
from __future__ import annotations
import pandas as pd
import numpy as np


def atr(df: pd.DataFrame, length: int = 14) -> pd.Series:
    """Average True Range (Wilder smoothing)."""
    h, l, c = df.high, df.low, df.close
    tr = pd.concat([(h - l), (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1.0 / length, adjust=False, min_periods=length).mean()


def efficiency_ratio(close: pd.Series, length: int = 14) -> pd.Series:
    """Kaufman Efficiency Ratio: |net change| / sum(|changes|).

    0.0 = pure chop (price wiggled but went nowhere);
    1.0 = perfect directional move.

    Causal: uses close[i-length..i].
    """
    diff = close.diff().abs()
    net = (close - close.shift(length)).abs()
    denom = diff.rolling(length, min_periods=length).sum()
    return net / denom.replace(0, np.nan)


def choppiness_index(high: pd.Series, low: pd.Series, close: pd.Series, length: int = 14) -> pd.Series:
    """Choppiness Index (Ehlers/Fish). 0 = strong trend, 100 = chop/range."""
    hh = high.rolling(length, min_periods=length).max()
    ll = low.rolling(length, min_periods=length).min()
    rng_sum = (high - low).clip(lower=1e-9).rolling(length, min_periods=length).sum()
    ci = 100.0 * (np.log10(rng_sum) - np.log10((hh - ll).replace(0, np.nan))) / np.log10(length)
    return ci


def adx(high: pd.Series, low: pd.Series, close: pd.Series, length: int = 14) -> pd.Series:
    """Welles Wilder ADX."""
    up = high.diff()
    dn = -low.diff()
    plus_dm = ((up > dn) & (up > 0)) * up
    minus_dm = ((dn > up) & (dn > 0)) * dn
    tr = pd.concat([(high - low), (high - close.shift()).abs(),
                    (low - close.shift()).abs()], axis=1).max(axis=1)
    alpha = 1.0 / length
    a = tr.ewm(alpha=alpha, adjust=False, min_periods=length).mean()
    plus_di = 100 * plus_dm.ewm(alpha=alpha, adjust=False, min_periods=length).mean() / a
    minus_di = 100 * minus_dm.ewm(alpha=alpha, adjust=False, min_periods=length).mean() / a
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    return dx.ewm(alpha=alpha, adjust=False, min_periods=length).mean()


def attach_regime_features(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of `df` with a standard set of causal regime features added.

    Features added: atr14, er14, adx14, chop14. These are computed strictly on the
    OHLC frame BEFORE signal construction, so filtering a signal by (er14 >= x)
    at decision bar j uses only information known at j.

    NOTE TO CALLERS: signals built by triple_v1_2.build fire at ROW i (entry bar
    open) based on decision bar j=i-1. When using these features to gate entries,
    shift by 1 (feature.shift(1)) so the feature at j (decision bar) controls the
    signal at i (entry bar). See core/canonical_runs.py::_apply_er_filter.
    """
    out = df.copy()
    out["atr14"] = atr(out, 14)
    out["er14"] = efficiency_ratio(out.close, 14)
    out["adx14"] = adx(out.high, out.low, out.close, 14)
    out["chop14"] = choppiness_index(out.high, out.low, out.close, 14)
    return out


# ---------------------------------------------------------------------------
# Multi-timeframe (HTF → LTF) causal alignment
# ---------------------------------------------------------------------------

def align_htf_to_ltf_last_closed(
    ltf: pd.DataFrame,
    htf: pd.DataFrame,
    htf_value_cols: list[str],
    htf_time_col: str = "time",
    htf_bar_duration: pd.Timedelta | str = "1h",
) -> pd.DataFrame:
    """Align higher-timeframe feature series to a lower-timeframe frame using
    the LAST FULLY CLOSED HTF bar rule (user-mandated policy, 2026-08-12).

    Policy: an HTF indicator computed on H1/M30/M15 and used on M5 must reflect
    the last HTF bar whose close time is <= the LTF decision bar's time. The
    currently-forming HTF bar MUST NOT be used (it contains future information
    from the perspective of the LTF decision bar).

    For example, on M5 at 08:55 (decision bar for entry at 09:00), the last
    closed H1 bar is the 07:00 bar (closes 08:00). The 08:00 H1 bar is still
    forming and is NOT available until it closes at 09:00.

    Args:
        ltf: lower-timeframe frame (must have a 'time' column).
        htf: higher-timeframe frame (must have `htf_time_col` and `htf_value_cols`).
        htf_value_cols: columns in htf to carry to ltf.
        htf_time_col: name of timestamp column in htf.
        htf_bar_duration: duration of one HTF bar ('1h', '30min', '15min', etc.).

    Returns:
        DataFrame with columns ['time'] + htf_value_cols, one row per ltf row,
        suitable for joining to the LTF frame on 'time'. Values for the first
        LTF bars before any HTF bar closes will be NaN and must be handled by
        the caller (fillna or drop).
    """
    duration = pd.Timedelta(htf_bar_duration)
    h = htf[[htf_time_col] + list(htf_value_cols)].copy()
    h = h.rename(columns={htf_time_col: "time"})
    h = h.sort_values("time")
    # HTF bar opens at h.time; closes at h.time + duration. Available at close.
    h["_available_at"] = h["time"] + duration
    out = pd.merge_asof(
        ltf[["time"]].sort_values("time"),
        h[["_available_at"] + list(htf_value_cols)].sort_values("_available_at"),
        left_on="time", right_on="_available_at", direction="backward",
    )
    out = out.drop(columns=["_available_at"])
    return out

