from __future__ import annotations
import hashlib
from pathlib import Path
import pandas as pd
import numpy as np

REQUIRED = ("time", "open", "high", "low", "close")
SERVER_UTC_OFFSET_HOURS = 3  # LiteFinance MT5 XAUUSD_o server is UTC+3

def _norm(col: str) -> str:
    c = col.strip().strip("<>").lower()
    return {"date":"date", "time":"time", "open":"open", "high":"high", "low":"low", "close":"close", "o":"open", "h":"high", "l":"low", "c":"close"}.get(c, c)

def _digest(df: pd.DataFrame) -> str:
    return hashlib.sha256(pd.util.hash_pandas_object(df, index=False).values.tobytes()).hexdigest()[:16]

def _finalize(df: pd.DataFrame, path: Path, initial: int, spread_col: str | None = None) -> tuple[pd.DataFrame, dict]:
    for c in ("open","high","low","close"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    if spread_col and spread_col in df.columns:
        df[spread_col] = pd.to_numeric(df[spread_col], errors="coerce")
    num_cols = ["open","high","low","close"] + ([spread_col] if spread_col and spread_col in df.columns else [])
    df = df.dropna(subset=["time","open","high","low","close"]).sort_values("time").drop_duplicates("time").reset_index(drop=True)
    bad = (df.high < df.low) | (df.high < df.open) | (df.high < df.close) | (df.low > df.open) | (df.low > df.close)
    rejected = int(bad.sum())
    df = df.loc[~bad].copy().reset_index(drop=True)
    diffs = df.time.diff().dropna()
    cadence = diffs.median() if not diffs.empty else pd.Timedelta(0)
    gaps = int((diffs > cadence * 3).sum()) if cadence > pd.Timedelta(0) else 0
    spread_med = None
    if spread_col and spread_col in df.columns:
        spread_med = float(df[spread_col].median())
    digest = _digest(df)
    return df, {"source": str(path), "rows_input": initial, "rows_valid": len(df), "invalid_ohlc_removed": rejected, "cadence": str(cadence), "gaps_over_3x": gaps, "median_reported_spread": spread_med, "data_hash": digest}

def load_ohlc(path: str | Path) -> tuple[pd.DataFrame, dict]:
    """Load standard OHLC CSV: columns time,open,high,low,close[,spread].
    Accepts MT5 exports with separate <DATE>,<TIME> columns and GOLD*.txt tab format.

    NOTE: Per the frozen convention, MT5 export timestamps are broker SERVER time
    (UTC+3) but are deliberately parsed as tz-aware UTC WITHOUT shifting the wall
    clock value. The signal builders (`triple_v1_2.build`, `v8_v1_2.build`) then
    subtract `server_utc_offset_hours` (default 3) to produce true UTC. This
    convention produced the parity-verified virtual ledgers (156/156 signals,
    142/142 virtual trades) and must be preserved to keep signal parity.
    """
    path = Path(path)
    for sep in ("\t", ",", ";"):
        sample = pd.read_csv(path, sep=sep, nrows=3)
        if len(sample.columns) >= 4:
            break
    raw = pd.read_csv(path, sep=sep)
    raw.columns = [_norm(c) for c in raw.columns]
    initial = len(raw)
    if "date" in raw and "time" in raw:
        raw["time"] = raw["date"].astype(str).str.replace(".", "-", regex=False) + " " + raw["time"].astype(str)
    missing = [c for c in REQUIRED if c not in raw]
    if missing:
        raise ValueError(f"Missing OHLC fields: {missing}; found {list(raw.columns)}")
    extras = [c for c in ("tickvol", "vol", "spread") if c in raw.columns]
    df = raw[list(REQUIRED) + extras].copy()
    # Label as UTC but DO NOT shift values (server wall clock treated as UTC-labelled;
    # the builder subtracts 3h to convert to true UTC).
    df["time"] = pd.to_datetime(df["time"], errors="coerce", utc=True)
    return _finalize(df, path, initial, "spread")

def load_preflight_m5(path: str | Path) -> tuple[pd.DataFrame, dict]:
    """Load QF_Preflight_PERIOD_M5_Rates.csv format.

    Columns: server_bar_open,symbol,timeframe,open,high,low,close,tick_volume,spread_points,real_volume
    Server bar timestamps are broker server (UTC+3) wall-clock. To stay consistent
    with the frozen signal-parity convention we label them tz-aware UTC without
    shifting (same as load_ohlc); the builders subtract 3h.
    A `spread_points` column is kept (in points ×100 = cents-of-dollar for XAUUSD_o)
    and a convenience `spread_price` column (points × 0.01) is added as well.
    """
    path = Path(path)
    raw = pd.read_csv(path)
    raw.columns = [_norm(c) for c in raw.columns]
    initial = len(raw)
    needed = ["server_bar_open","open","high","low","close"]
    missing = [c for c in needed if c not in raw.columns]
    if missing:
        raise ValueError(f"Preflight CSV missing fields {missing}; found {list(raw.columns)}")
    df = pd.DataFrame({
        "time": pd.to_datetime(raw["server_bar_open"], format="%Y.%m.%d %H:%M", errors="coerce", utc=True),
        "open": raw["open"], "high": raw["high"], "low": raw["low"], "close": raw["close"],
    })
    # Fallback: if strict format failed (e.g. ISO timestamps from canonicalized copies), parse freely
    if df["time"].isna().all():
        df["time"] = pd.to_datetime(raw["server_bar_open"], errors="coerce", utc=True)
    if "spread_points" in raw.columns:
        df["spread_points"] = pd.to_numeric(raw["spread_points"], errors="coerce")
        # XAUUSD_o point = 0.01; spread_price = spread_points * point.
        df["spread_price"] = df["spread_points"] * 0.01
    if "tick_volume" in raw.columns:
        df["tickvol"] = pd.to_numeric(raw["tick_volume"], errors="coerce")
    return _finalize(df, path, initial, "spread_points")

def demo_data(n: int=2500) -> pd.DataFrame:
    rng = np.random.default_rng(7)
    close = 2300 + np.cumsum(rng.normal(0, 2.2, n))
    op = np.r_[close[0], close[:-1]]
    spread = rng.uniform(.4, 3.5, n)
    return pd.DataFrame({"time": pd.date_range("2024-01-01", periods=n, freq="5min", tz="UTC"), "open":op, "high":np.maximum(op, close)+spread, "low":np.minimum(op, close)-spread, "close":close})
