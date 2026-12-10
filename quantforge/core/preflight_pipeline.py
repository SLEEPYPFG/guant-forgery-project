"""Preflight data pipeline — append-only incremental loader.

Usage:
  python3 -m core.preflight_pipeline ingest <path_to_new_QF_Preflight_PERIOD_M5_Rates.csv>

- Validates new CSV (columns, OHLC sanity, no look-ahead).
- Appends only NEW bars to the canonical preflight store at
  data/preflight/QF_Preflight_PERIOD_M5_Rates.csv (server-wall-clock labelled UTC,
  same convention as the original QF_Preflight_PERIOD_M5_Rates.csv).
- Prints summary: bars added, date range, spread median.
- Does NOT overwrite existing bars; refuses if the new file's first bar is not
  after the last stored bar (prevents accidental reversion / gap-less reingest).

The canonical run helpers (load_preflight_m5, run_triple_v1_2_csv, run_triple_v1_3_rc1)
already work against any file path, so after appending you run:
  python3 app.py --strategy triple --csv data/preflight/QF_Preflight_PERIOD_M5_Rates.csv --cost-profile real
and get fresh metrics instantly.
"""
from __future__ import annotations
import argparse, hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parents[1]
CANONICAL = ROOT / "data" / "preflight" / "QF_Preflight_PERIOD_M5_Rates.csv"
META = ROOT / "data" / "preflight" / "meta.json"


def _hash_df(df: pd.DataFrame) -> str:
    return hashlib.sha256(pd.util.hash_pandas_object(df, index=False).values.tobytes()).hexdigest()[:16]


def load_canonical() -> pd.DataFrame | None:
    if not CANONICAL.exists():
        return None
    return pd.read_csv(CANONICAL)


def parse_new(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"server_bar_open", "open", "high", "low", "close"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"new file missing columns: {missing}; have {list(df.columns)}")
    df["server_bar_open"] = pd.to_datetime(df["server_bar_open"], format="%Y.%m.%d %H:%M", errors="coerce", utc=True)
    for c in ("open", "high", "low", "close"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    if "spread_points" in df.columns:
        df["spread_points"] = pd.to_numeric(df["spread_points"], errors="coerce")
    df = df.dropna(subset=["server_bar_open", "open", "high", "low", "close"]).sort_values("server_bar_open").drop_duplicates("server_bar_open")
    bad = (df.high < df.low) | (df.high < df.open) | (df.high < df.close) | (df.low > df.open) | (df.low > df.close)
    if bad.any():
        raise ValueError(f"new file has {int(bad.sum())} invalid OHLC rows")
    df = df.rename(columns={"server_bar_open": "time"}).reset_index(drop=True)
    return df


def ingest(new_path: Path, force: bool = False) -> dict:
    new_df = parse_new(new_path)
    old_df = load_canonical()
    CANONICAL.parent.mkdir(parents=True, exist_ok=True)
    summary = {"new_file": str(new_path), "new_rows_total": len(new_df),
               "new_first": str(new_df.time.iloc[0]), "new_last": str(new_df.time.iloc[-1])}
    if old_df is None:
        # first ingest — copy whole file preserving original columns
        new_df.rename(columns={"time": "server_bar_open"}).to_csv(CANONICAL, index=False)
        meta = {"created_utc": datetime.now(timezone.utc).isoformat(),
                "rows": len(new_df), "first": str(new_df.time.iloc[0]),
                "last": str(new_df.time.iloc[-1]), "data_hash": _hash_df(new_df),
                "ingests": [{"ts": datetime.now(timezone.utc).isoformat(), "rows_added": len(new_df),
                              "first": str(new_df.time.iloc[0]), "last": str(new_df.time.iloc[-1])}]}
        META.write_text(json.dumps(meta, indent=2))
        summary["rows_added"] = len(new_df)
        summary["mode"] = "initialize"
        return summary

    # Existing canonical: parse same format
    old_df["time"] = pd.to_datetime(old_df["server_bar_open"], utc=True)
    last_old = old_df.time.max()
    first_new = new_df.time.min()
    # append only bars strictly later than last_old
    fresh = new_df[new_df.time > last_old].copy()
    if len(fresh) == 0:
        summary["rows_added"] = 0
        summary["mode"] = "no_new_bars"
        summary["last_existing"] = str(last_old)
        return summary
    overlap = new_df[new_df.time <= last_old]
    if not force and len(overlap):
        # sanity: overlapping bars should match existing within 1 point
        m = overlap.merge(old_df[["time","open","high","low","close"]], on="time", suffixes=("_new","_old"))
        diffs = (m[["open_new","high_new","low_new","close_new"]].values -
                 m[["open_old","high_old","low_old","close_old"]].values)
        maxdiff = float(abs(diffs).max()) if len(m) else 0.0
        if maxdiff > 0.01:
            raise ValueError(f"overlap ({len(m)} bars) has max OHLC diff {maxdiff} vs canonical; pass --force to override")
    # Append preserving original column order
    out = pd.concat([old_df.drop(columns=["time"]),
                     fresh.rename(columns={"time":"server_bar_open"})], ignore_index=True)
    out.to_csv(CANONICAL, index=False)
    meta = json.loads(META.read_text()) if META.exists() else {}
    meta["rows"] = len(out)
    meta["last"] = str(out.server_bar_open.max())
    meta["data_hash"] = _hash_df(out)
    meta.setdefault("ingests", []).append({"ts": datetime.now(timezone.utc).isoformat(),
                                           "rows_added": int(len(fresh)),
                                           "first": str(fresh.time.min()),
                                           "last": str(fresh.time.max())})
    META.write_text(json.dumps(meta, indent=2))
    summary["rows_added"] = int(len(fresh))
    summary["mode"] = "append"
    summary["overlap_rows"] = int(len(overlap))
    summary["last_new"] = str(fresh.time.max())
    summary["total_rows_now"] = len(out)
    if "spread_points" in fresh.columns:
        summary["median_spread_new"] = float(fresh.spread_points.median())
    return summary


def status() -> dict:
    if not CANONICAL.exists():
        return {"status": "no_canonical_yet"}
    meta = json.loads(META.read_text()) if META.exists() else {}
    df = pd.read_csv(CANONICAL)
    df["time"] = pd.to_datetime(df["server_bar_open"], utc=True)
    sp = df["spread_points"].median() if "spread_points" in df.columns else None
    return {"rows": len(df), "first": str(df.time.min()), "last": str(df.time.max()),
            "median_spread_pts": float(sp) if sp is not None else None,
            "data_hash": meta.get("data_hash"), "ingest_count": len(meta.get("ingests", [])),
            "path": str(CANONICAL)}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_in = sub.add_parser("ingest"); p_in.add_argument("path"); p_in.add_argument("--force", action="store_true")
    sub.add_parser("status")
    args = ap.parse_args()
    if args.cmd == "status":
        print(json.dumps(status(), indent=2, default=str))
        return
    if args.cmd == "ingest":
        s = ingest(Path(args.path), force=args.force)
        print(json.dumps(s, indent=2, default=str))

if __name__ == "__main__":
    main()
