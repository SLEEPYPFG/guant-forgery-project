"""Reconcile a V1.2.2 VirtualBackfill CSV against the Python canonical ledger.

Usage:
  python3 research/reconcile_v122_backfill.py <path_to_QF_Triple_SR_V1_2_VirtualBackfill.csv> [<rates_csv>]

If rates_csv is omitted, uses data/preflight/QF_Preflight_PERIOD_M5_Rates.csv.
Uses MOCK costs (spread=$0.35, slip=$0.03, $10/RT commission) to match V1.2.2
MQ5 default inputs.
"""
from __future__ import annotations
import sys, json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from core.canonical_runs import (
    run_triple_v1_2, TRIPLE_V1_2_COSTS, TRIPLE_V1_2_RISK, _apply_rollover_signal_block
)
from core.data import load_preflight_m5, load_ohlc
from core.triple_v1_2 import build as build_triple
from core.execution_lab import run_execution_lab, ExecutionProfile


V122 = ExecutionProfile(
    name="v122_parity", stop_mode="fixed", stop_value=16.0,
    target_mode="fixed", target_value=16.0, partial_fraction=0.0, partial_target_r=0.0,
    breakeven_r=1.0/16.0, trail_mode="step", trail_delay_bars=5,
    trail_step_trigger=3.0, trail_step_size=4.0, max_hold_bars=72,
    reverse_mode="ignore", rollover_flat_utc_hour=20, rollover_flat_utc_minute=55,
)
COSTS = TRIPLE_V1_2_COSTS()  # mock: spread=$0.35, slip=$0.03, RT comm $10/lot
RISK = TRIPLE_V1_2_RISK(1000.0)


def pair_trades(events: pd.DataFrame) -> pd.DataFrame:
    rows = []; cur = None
    for _, r in events.iterrows():
        if r["event"] == "VIRTUAL_ENTRY":
            if cur is not None:
                cur["exit_time"] = None; rows.append(cur)
            cur = {"entry_time": r["utc_time"], "side": r["side"], "entry_px": r["virtual_price"]}
        elif isinstance(r["event"], str) and r["event"].startswith("VIRTUAL_EXIT_") and cur:
            cur["exit_time"] = r["utc_time"]; cur["exit_px"] = r["virtual_price"]
            cur["reason"] = r["event"].replace("VIRTUAL_EXIT_", "")
            try:
                cur["mq_pnl"] = float(str(r["note"]).split("pnl=")[1].split()[0])
            except:
                cur["mq_pnl"] = None
            rows.append(cur); cur = None
    if cur:
        cur["exit_time"] = None; rows.append(cur)
    return pd.DataFrame(rows)


def reconcile(mq_path: Path, rates_path: Path | None):
    events = pd.read_csv(mq_path)
    events["server_time"] = pd.to_datetime(events["server_time"], format="%Y.%m.%d %H:%M", errors="coerce", utc=True)
    events["utc_time"] = pd.to_datetime(events["utc_time"], format="%Y.%m.%d %H:%M", errors="coerce", utc=True)
    mq = pair_trades(events)
    mq_closed = mq[mq.exit_time.notna()].reset_index(drop=True)

    if rates_path is None:
        rates_path = ROOT/"data/preflight"/"QF_Preflight_PERIOD_M5_Rates.csv"
    header = open(rates_path, encoding="utf-8-sig").readline().lower()
    df, meta = load_preflight_m5(rates_path) if "server_bar_open" in header else load_ohlc(rates_path)

    t_min = events.utc_time.min(); t_max = events.utc_time.max()
    window = df[(df.time >= t_min - pd.Timedelta(days=3)) & (df.time <= t_max + pd.Timedelta(days=1))].copy()
    sig = build_triple(window); sig = _apply_rollover_signal_block(sig, 20, 55)
    led, s = run_execution_lab(sig, V122, COSTS, initial_equity=RISK.initial_equity, risk_pct=RISK.risk_pct)
    py = led[led.exit_time.notna()].reset_index(drop=True) if "exit_time" in led.columns else led

    diffs = []; mismatch = []
    n = min(len(mq_closed), len(py))
    for i in range(n):
        m = mq_closed.iloc[i]; p = py.iloc[i]
        t_match = abs((m.entry_time - p.entry_time).total_seconds()) < 300
        s_match = (m.side == ("LONG" if p.side==1 else "SHORT"))
        d = abs(m.mq_pnl - p.pnl) if m.mq_pnl is not None else 999
        if t_match and s_match:
            diffs.append(d)
        else:
            mismatch.append({"i":i,"mq":m.to_dict(),"py":p.to_dict()})

    out = {
        "mq5_file": str(mq_path),
        "rates_file": str(rates_path),
        "mq5_events": len(events),
        "mq5_entries": int((events.event=="VIRTUAL_ENTRY").sum()),
        "mq5_exits": int(events.event.str.startswith("VIRTUAL_EXIT_").sum()) if hasattr(events.event,'str') else 0,
        "mq_closed_trades": len(mq_closed),
        "py_trades": len(led),
        "entry_time_side_matches": len(diffs),
        "max_pnl_diff": max(diffs) if diffs else None,
        "mean_pnl_diff": (sum(diffs)/len(diffs)) if diffs else None,
        "p95_pnl_diff": sorted(diffs)[int(len(diffs)*0.95)] if len(diffs)>10 else None,
        "mismatch_count": len(mismatch),
        "py_summary": {
            "trades": len(led),
            "win_rate": float((led.pnl>0).mean()) if len(led) else None,
            "profit_factor": float(led[led.pnl>0].pnl.sum()/abs(led[led.pnl<0].pnl.sum())) if len(led) and (led.pnl<0).any() else None,
            "net_pct": s["return_pct"],
            "max_dd_pct": s["max_drawdown_pct"],
        },
        "mq5_event_counts": events.event.value_counts().to_dict(),
        "friction_tolerance": 0.40,  # spread 0.35 + slip 0.03, allow rounding
    }
    out_path = ROOT/"reports"/f"V122_PARITY_{pd.Timestamp.utcnow().strftime('%Y%m%d_%H%M')}.json"
    out_path.write_text(json.dumps(out, indent=2, default=str))

    tol = out["friction_tolerance"]
    ok = (out["mismatch_count"]==0 and out["max_pnl_diff"] is not None and out["max_pnl_diff"] < tol)
    print(json.dumps({k:v for k,v in out.items() if k!='mq5_event_counts'}, indent=2, default=str))
    print(f"\nMQ event counts: {out['mq5_event_counts']}")
    if ok:
        print(f"\n✅ PARITY OK: {len(diffs)}/{len(mq_closed)} trades match, max PnL diff ${out['max_pnl_diff']:.3f} < ${tol} friction tolerance.")
    else:
        print(f"\n❌ PARITY ISSUES: {out['mismatch_count']} mismatches, max diff ${out['max_pnl_diff']}.")
    print(f"Report: {out_path}")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: reconcile_v122_backfill.py <mq5_csv> [rates_csv]")
    mq5 = Path(sys.argv[1])
    rates = Path(sys.argv[2]) if len(sys.argv)>=3 else None
    reconcile(mq5, rates)
