"""Reconcile a V1.3 VirtualBackfill CSV against the Python canonical ledger.

Usage:
  python3 research/reconcile_v13_backfill.py <path_to_QF_Triple_SR_V1_3_VirtualBackfill.csv> [<rates_csv>]

If rates_csv is omitted, uses uploads/QF_Preflight_PERIOD_M5_Rates.csv.
Prints a reconciliation report; writes results to reports/V13_BACKFILL_PARITY_*.json.
"""
from __future__ import annotations
import sys, json, hashlib
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT))

from core.canonical_runs import run_triple_v1_3_rc1, costs_with_real_spread
from core.data import load_preflight_m5, load_ohlc


EVENT_ENTRY = "VIRTUAL_ENTRY"
EVENT_EXIT_PREFIX = "VIRTUAL_EXIT_"


def load_events(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["server_time"] = pd.to_datetime(df["server_time"], format="%Y.%m.%d %H:%M", errors="coerce", utc=True)
    df["utc_time"] = pd.to_datetime(df["utc_time"], format="%Y.%m.%d %H:%M", errors="coerce", utc=True)
    return df


def pair_trades(events: pd.DataFrame) -> pd.DataFrame:
    """Pair VIRTUAL_ENTRY with the next VIRTUAL_EXIT_* to produce a ledger."""
    rows = []
    cur = None
    for _, r in events.iterrows():
        if r["event"] == EVENT_ENTRY:
            if cur is not None:
                # orphan entry (shouldn't happen unless file truncated)
                cur["exit_time"] = None; rows.append(cur)
            cur = {"entry_time": r["utc_time"], "side": r["side"],
                   "entry_px": r["virtual_price"], "entry_note": r["note"]}
        elif isinstance(r["event"], str) and r["event"].startswith(EVENT_EXIT_PREFIX) and cur is not None:
            reason = r["event"].replace(EVENT_EXIT_PREFIX, "")
            cur["exit_time"] = r["utc_time"]; cur["exit_px"] = r["virtual_price"]
            cur["reason"] = reason; cur["exit_note"] = r["note"]
            rows.append(cur); cur = None
    if cur is not None:
        cur["exit_time"] = None; rows.append(cur)
    return pd.DataFrame(rows)


def reconcile(mq5_path: Path, rates_path: Path | None):
    if rates_path is None:
        rates_path = ROOT.parent / "uploads" / "QF_Preflight_PERIOD_M5_Rates.csv"
    # detect rates format
    header = open(rates_path).readline().lower()
    if "server_bar_open" in header:
        df, meta = load_preflight_m5(rates_path)
    else:
        df, meta = load_ohlc(rates_path)
    costs = costs_with_real_spread(df)
    # Run Python canonical V1.3 over same date range as the MQ5 file covers
    events = load_events(mq5_path)
    if events.empty:
        return {"error": "no events parsed"}
    t_min = events.utc_time.min(); t_max = events.utc_time.max()
    window = df[(df.time >= t_min - pd.Timedelta(days=3)) & (df.time <= t_max + pd.Timedelta(days=1))].copy()
    result = run_triple_v1_3_rc1(window, costs=costs)
    py_ledger = result.ledger.copy()
    mq_ledger = pair_trades(events)
    # Drop open-at-end trades for parity compare
    mq_closed = mq_ledger[mq_ledger.exit_time.notna()].reset_index(drop=True)
    py_closed = py_ledger[py_ledger.exit_time.notna()].reset_index(drop=True) if "exit_time" in py_ledger.columns else py_ledger
    # Match by entry_time + side
    n_match = 0
    pnls = []
    mismatches = []
    for i in range(min(len(mq_closed), len(py_closed))):
        m = mq_closed.iloc[i]
        p = py_closed.iloc[i]
        t_match = abs((m["entry_time"] - p["entry_time"]).total_seconds()) < 300 if "entry_time" in py_closed.columns else False
        side_match = (m["side"] == ("LONG" if p["side"]==1 else "SHORT"))
        # PnL from MQ5: parse note "pnl=X.XX"
        try:
            m_pnl = float(str(m["exit_note"]).split("pnl=")[1].split()[0])
        except Exception:
            m_pnl = None
        p_pnl = float(p["pnl"])
        if t_match and side_match and m_pnl is not None:
            n_match += 1
            pnls.append(abs(m_pnl - p_pnl))
        else:
            mismatches.append({"i":i,"mq":m.to_dict(),"py":p.to_dict()})
    out = {
        "mq5_file": str(mq5_path),
        "rates_file": str(rates_path),
        "mq5_events": len(events),
        "mq5_entries": int((events.event==EVENT_ENTRY).sum()),
        "mq5_exits": int(events.event.str.startswith(EVENT_EXIT_PREFIX).sum()) if hasattr(events.event,'str') else 0,
        "mq5_closed_trades": len(mq_closed),
        "py_trades": len(py_ledger),
        "py_closed_trades": len(py_closed),
        "entry_direction_time_matches": n_match,
        "max_pnl_diff": max(pnls) if pnls else None,
        "mean_pnl_diff": (sum(pnls)/len(pnls)) if pnls else None,
        "mismatch_count": len(mismatches),
        "mismatches_sample": mismatches[:5],
        "py_summary": result.summary,
        "mq5_event_counts": events.event.value_counts().to_dict(),
    }
    out_path = ROOT/"reports"/f"V13_BACKFILL_PARITY_{pd.Timestamp.utcnow().strftime('%Y%m%d_%H%M')}.json"
    out_path.write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps({k:v for k,v in out.items() if k!="mismatches_sample"}, indent=2, default=str))
    if out["max_pnl_diff"] is not None and out["max_pnl_diff"] < 0.011 and out["mismatch_count"]==0:
        print("\nPARITY OK: all closed trades match within $0.01.")
    else:
        print(f"\nPARITY ISSUES: {out['mismatch_count']} mismatches, max PnL diff ${out['max_pnl_diff']}.")
    print(f"Full report: {out_path}")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: reconcile_v13_backfill.py <mq5_csv> [rates_csv]")
    mq5 = Path(sys.argv[1])
    rates = Path(sys.argv[2]) if len(sys.argv)>=3 else None
    reconcile(mq5, rates)
