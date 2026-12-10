"""Causal conviction-tier filters used by V1.2.3 / V1.3 Full Stack.

Two external, portable filters extracted from the SRB Pro library audit
(archived in research/srb/ARCHIVE_SRB_PRO_V1/).  Both read ONLY from bars
strictly BEFORE the decision bar — no future leak.

Tier classification (per V1.2.3 hypothesis — see research/srb/V123_* reports):

    Tier A : TA signal AND trend_ali AND ravand MTF all agree      -> high conviction, size UP
    Tier B : TA signal agrees with trend_ali but ravand OPPOSES   -> empirically negative E/T, BLOCKED
    Tier C : everything else (TA fires, trend_ali neutral/opposed, ravand neutral/agree) -> base/smaller size

The filters operate on M5 closes but trend_ali uses a long HMA (360 bars ≈
30 hours) for macro regime, and ravand resamples to M18 + H1 for multi-TF
Heikin-Ashi agreement.
"""
from __future__ import annotations
import numpy as np
import pandas as pd


def _wma(x: np.ndarray, p: int) -> np.ndarray:
    n = len(x); out = np.full(n, np.nan)
    w = np.arange(1, p + 1, dtype=float); ws = w.sum()
    for i in range(p - 1, n):
        out[i] = x[i - p + 1:i + 1] @ w / ws
    return out


def hma(close: np.ndarray, p: int) -> np.ndarray:
    """Hull Moving Average (Hull 2005)."""
    h = max(1, p // 2); sq = int(np.sqrt(p))
    return _wma(2.0 * _wma(close, h) - _wma(close, p), sq)


def trend_ali_signal(close: np.ndarray, length: int = 60, mult: float = 6.0) -> np.ndarray:
    """SRB trend_ali macro-regime filter.

    Returns +1 (bullish), -1 (bearish), 0 (warm-up/unknown) per bar.
    Looks at the slope of a slow HMA (length*mult bars ≈ 360 M5 bars ≈ 30h).
    Decision at bar j uses data up to j; compares hma[j] vs hma[j-2].
    """
    hull = hma(close.astype(float), int(length * mult))
    n = len(close); out = np.zeros(n, dtype=np.int8)
    for i in range(2, n):
        if np.isnan(hull[i]) or np.isnan(hull[i - 2]):
            continue
        out[i] = 1 if hull[i] > hull[i - 2] else -1
    return out


def _ha_bullish(resampled: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Heikin-Ashi bullish boolean (close > open) aligned to the resampled index."""
    hc = (resampled.open + resampled.high + resampled.low + resampled.close) / 4.0
    n = len(resampled); ho = np.empty(n); ho[0] = resampled.open.iloc[0]
    for i in range(1, n):
        ho[i] = (ho[i - 1] + hc.iloc[i - 1]) / 2.0
    t = pd.to_datetime(resampled['time']).values
    bull = (hc.values > ho).astype(np.int8)
    return t, bull


def ravand_signal(df_m5: pd.DataFrame) -> np.ndarray:
    """SRB ravand multi-timeframe Heikin-Ashi confirmation.

    Resamples the M5 frame to M18 and H1, builds HA on each, and marks an M5 bar
    +1 if both MTF HAs are bullish, -1 if both bearish, 0 otherwise.
    Strictly causal: an M5 bar looks up the most recent COMPLETED MTF candle.
    """
    m18 = (df_m5.set_index('time')[['open', 'high', 'low', 'close']]
             .resample('18min', label='right', closed='right')
             .agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'})
             .dropna().reset_index())
    h1 = (df_m5.set_index('time')[['open', 'high', 'low', 'close']]
            .resample('60min', label='right', closed='right')
            .agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'})
            .dropna().reset_index())
    t18, b18 = _ha_bullish(m18)
    t60, b60 = _ha_bullish(h1)
    t = pd.to_datetime(df_m5['time']).values
    n = len(t); out = np.zeros(n, dtype=np.int8)
    j18 = 0; j60 = 0; n18 = len(t18); n60 = len(t60)
    for i in range(n):
        ti = t[i]
        while j18 + 1 < n18 and t18[j18 + 1] < ti:
            j18 += 1
        while j60 + 1 < n60 and t60[j60 + 1] < ti:
            j60 += 1
        if t18[j18] >= ti or t60[j60] >= ti:
            continue  # warm-up
        v18 = b18[j18] * 2 - 1; v60 = b60[j60] * 2 - 1
        if v18 == 1 and v60 == 1:
            out[i] = 1
        elif v18 == -1 and v60 == -1:
            out[i] = -1
    return out


def classify_tiers(signals: pd.DataFrame, df_m5: pd.DataFrame) -> np.ndarray:
    """Classify every exec_signal into Tier 1/2/3 (0 = no signal).

    Uses decision-bar (j=i-1) values: shifted by 1 bar so that at entry row i
    we read trend_ali/ravand from the CLOSED bar j=i-1 (causal).

        Tier 1 (A) : signal direction matches BOTH trend_ali and ravand.
        Tier 2 (B) : signal direction matches trend_ali but ravand OPPOSES it.
        Tier 3 (C) : signal fires but neither A nor B conditions hold
                     (trend_ali neutral/opposed, or ravand neutral/agree but
                      trend_ali opposed).
    """
    closes = df_m5['close'].values
    ta = trend_ali_signal(closes)
    ta_dec = pd.Series(ta).shift(1).fillna(0).values.astype(np.int8)
    rv = ravand_signal(df_m5[['time', 'open', 'high', 'low', 'close']])
    rv_dec = pd.Series(rv).shift(1).fillna(0).values.astype(np.int8)
    sig = signals['exec_signal'].values.astype(np.int8) if 'exec_signal' in signals.columns else np.zeros(len(signals), dtype=np.int8)
    tier = np.zeros(len(sig), dtype=np.int8)
    for i in range(len(sig)):
        s = sig[i]
        if s == 0:
            continue
        want = int(np.sign(s))
        ta_match = (ta_dec[i] == want)
        rv_match = (rv_dec[i] == want)
        rv_oppose = (rv_dec[i] == -want)
        if ta_match and rv_match:
            tier[i] = 1
        elif ta_match and rv_oppose:
            tier[i] = 2
        else:
            tier[i] = 3
    return tier
