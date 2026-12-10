#!/usr/bin/env python3
"""QuantForge V1.2.3 MT5 parity gate.

Compares MT5 Strategy-Tester output against Python golden reference.

Usage:
  1. In MT5 Strategy Tester, run QF_Triple_SR_V1_2_3_StrategyTester with
     InpScenario=BASE (default) and InpTimeframe=M5, full history.
  2. Find the output folder (MT5 File -> Open Common Data Folder, or
     MQL5/Files/QF_V123_ST_<scenario>/).
  3. Copy Ledger.csv, Periods.csv, Summary.txt to:
        uploads/parity_run/<scenario>/
     e.g. uploads/parity_run/BASE/Ledger.csv
  4. Run:
        python scripts/parity/compare_parity.py --scenario BASE
  5. Exit code 0 = PASS, 1 = FAIL. All gates are printed PASS/FAIL.

Tolerances are encoded in the golden GOLDEN_Summary.json.
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "reports" / "parity_golden"
DEFAULT_UPLOAD = ROOT / "uploads" / "parity_run"


def parse_summary_txt(path: Path) -> dict:
    """Parse Summary.txt key=value into dict."""
    out = {}
    if not path.exists():
        return out
    for line in path.read_text().splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            k = k.strip().lower().replace(" ", "_")
            v = v.strip()
            try:
                out[k] = float(v) if "." in v or "e" in v.lower() else int(v)
            except ValueError:
                out[k] = v
    return out


def parse_time(s: str) -> pd.Timestamp:
    """Parse 'YYYY.MM.DD HH:MM' (server time UTC+3) to UTC naive timestamp."""
    try:
        ts = pd.to_datetime(s, format="%Y.%m.%d %H:%M")
    except Exception:
        ts = pd.to_datetime(s, errors="coerce")
    if pd.isna(ts):
        return pd.NaT
    # Server is UTC+3 -> subtract 3h to get UTC (matches golden which is UTC+3hr)
    return ts - pd.Timedelta(hours=3)


def compare_summary(gold: dict, mt5: dict, tols: dict) -> list[tuple[bool, str]]:
    checks = []
    # Exact integer counts (within small tolerance for exit-reason labeling differences)
    for key, tol_key in [
        ("trades", "trades_max_delta"),
        ("wins", "trades_max_delta"),
        ("losses", "trades_max_delta"),
        ("tier_a_trades", "trades_max_delta"),
        ("tier_c_trades", "trades_max_delta"),
        ("exit_stop", "exit_reason_mismatch_max"),
        ("exit_stop_tie", "exit_reason_mismatch_max"),
        ("exit_rollover", "exit_reason_mismatch_max"),
        ("exit_time", "exit_reason_mismatch_max"),
        ("exit_period_close", "exit_reason_mismatch_max"),
    ]:
        g = int(gold.get(key, 0))
        m = int(float(mt5.get(key, 0)))
        d = abs(g - m)
        tol = int(tols.get(tol_key, 3))
        ok = d <= tol
        checks.append((ok, f"  {key:25s} gold={g:5d}  mt5={m:5d}  delta={d}  tol=±{tol}  {'PASS' if ok else 'FAIL'}"))

    # Percent/relative metrics
    for key, rel_key, pp_key, label in [
        ("win_rate_pct", None, "win_rate_pct_max_pp", "WR (%)"),
        ("profit_factor", "profit_factor_max_rel", None, "PF"),
        ("net_pnl_after_wd", "net_pnl_max_rel", None, "Net $ after WD"),
        ("total_withdrawn", "net_pnl_max_rel", None, "Total WD $"),
        ("final_cash", "net_pnl_max_rel", None, "Final cash $"),
    ]:
        g = float(gold.get(key, 0))
        m = float(mt5.get(key, 0))
        d = abs(g - m)
        ok = True
        details = []
        if rel_key and g != 0:
            rel_tol = float(tols.get(rel_key, 0.05))
            rel = d / abs(g)
            if rel > rel_tol:
                ok = False
            details.append(f"rel={rel*100:.2f}% tol=±{rel_tol*100:.1f}%")
        if pp_key:
            pp_tol = float(tols.get(pp_key, 1.0))
            if d > pp_tol:
                ok = False
            details.append(f"abs={d:.2f}pp tol=±{pp_tol:.1f}pp")
        checks.append((ok, f"  {label:25s} gold={g:10.2f}  mt5={m:10.2f}  delta={d:8.2f}  {' '.join(details)}  {'PASS' if ok else 'FAIL'}"))
    return checks


def compare_ledger(gold_led: pd.DataFrame, mt5_led: pd.DataFrame, pnl_tol: float, time_bars_tol: int) -> list[tuple[bool, str]]:
    """Trade-by-trade comparison, matched by index order."""
    checks = []
    n_g = len(gold_led)
    n_m = len(mt5_led)
    n = min(n_g, n_m)
    checks.append((abs(n_g - n_m) <= 3,
        f"  trade count              gold={n_g}  mt5={n_m}  {'PASS' if abs(n_g-n_m)<=3 else 'FAIL'}"))
    # Side match rate
    sides_g = gold_led["side"].iloc[:n].values
    sides_m = mt5_led["side"].iloc[:n].str.upper().values
    side_match = (sides_g == sides_m).sum()
    ok_side = side_match >= n - 3
    checks.append((ok_side,
        f"  side match rate          {side_match}/{n}  {'PASS' if ok_side else 'FAIL'}"))
    # Tier match rate
    tier_g = gold_led["tier"].iloc[:n].astype(int).values
    tier_m = mt5_led["tier"].iloc[:n].astype(int).values
    tier_match = (tier_g == tier_m).sum()
    ok_tier = tier_match >= n - 5
    checks.append((ok_tier,
        f"  tier match rate          {tier_match}/{n}  {'PASS' if ok_tier else 'FAIL'}"))
    # Entry time (in bars, 5-min bars => tolerance in bars * 5min)
    tg = gold_led["entry_time_parsed"].iloc[:n]
    tm = mt5_led["entry_time_parsed"].iloc[:n]
    bar_diff = ((tg - tm).dt.total_seconds().abs() / 300.0).fillna(999)
    max_bar_diff = float(bar_diff.max()) if len(bar_diff) else 0
    ok_time = max_bar_diff <= time_bars_tol
    checks.append((ok_time,
        f"  entry time max bar-diff  {max_bar_diff:.2f} bars  tol=±{time_bars_tol} bars  {'PASS' if ok_time else 'FAIL'}"))
    # PnL per-trade tolerance
    pnl_g = gold_led["pnl"].iloc[:n].astype(float).values
    pnl_m = mt5_led["pnl"].iloc[:n].astype(float).values
    pnl_diff = abs(pnl_g - pnl_m)
    pnl_max = float(pnl_diff.max()) if len(pnl_diff) else 0
    pnl_mean = float(pnl_diff.mean()) if len(pnl_diff) else 0
    # Big-PnL outliers (>tol)
    n_outliers = int((pnl_diff > pnl_tol * 3).sum())
    ok_pnl = n_outliers <= 5 and pnl_mean < pnl_tol
    checks.append((ok_pnl,
        f"  per-trade PnL mean|max   ${pnl_mean:.2f} | ${pnl_max:.2f}  outliers>${pnl_tol*3:.2f}={n_outliers}  {'PASS' if ok_pnl else 'FAIL'}"))
    return checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="BASE", choices=["BASE", "WORST"])
    ap.add_argument("--run-dir", default=str(DEFAULT_UPLOAD))
    args = ap.parse_args()

    gold_dir = GOLDEN / args.scenario
    run_dir = Path(args.run_dir) / args.scenario
    print(f"=== QF V1.2.3 parity gate: scenario={args.scenario} ===")
    print(f"  golden: {gold_dir}")
    print(f"  mt5:    {run_dir}")
    if not gold_dir.exists():
        print(f"  ERROR: golden not found. Run scripts/parity/gen_parity_golden.py first.", file=sys.stderr)
        sys.exit(2)
    if not run_dir.exists():
        print(f"  ERROR: MT5 run dir not found. Copy MT5 tester output to {run_dir}/", file=sys.stderr)
        sys.exit(2)

    with open(gold_dir / "GOLDEN_Summary.json") as f:
        gold = json.load(f)
    tols = gold.get("tolerances", {})

    mt5_summary = parse_summary_txt(run_dir / "Summary.txt")
    if not mt5_summary:
        print("  ERROR: no Summary.txt in MT5 run dir.", file=sys.stderr)
        sys.exit(2)

    print("\n--- Summary metrics ---")
    checks = compare_summary(gold, mt5_summary, tols)
    for ok, line in checks:
        print(line)

    print("\n--- Ledger (trade-by-trade) ---")
    led_g = pd.read_csv(gold_dir / "GOLDEN_Ledger.csv")
    mt5_path = run_dir / "Ledger.csv"
    if mt5_path.exists():
        led_m = pd.read_csv(mt5_path)
        # Strip SUMMARY row if present
        led_m = led_m[led_m["trade_idx"].astype(str).str.isdigit()].copy()
        led_g["entry_time_parsed"] = led_g["entry_time"].apply(parse_time)
        led_g["exit_time_parsed"] = led_g["exit_time"].apply(parse_time)
        led_m["entry_time_parsed"] = led_m["entry_time"].apply(parse_time)
        led_m["exit_time_parsed"] = led_m["exit_time"].apply(parse_time)
        led_m["pnl"] = pd.to_numeric(led_m["pnl"], errors="coerce")
        led_checks = compare_ledger(
            led_g, led_m,
            pnl_tol=float(tols.get("trade_pnl_max_abs", 1.0)),
            time_bars_tol=int(tols.get("trade_time_max_bars", 1)),
        )
        for ok, line in led_checks:
            print(line)
        checks.extend(led_checks)
    else:
        print("  Ledger.csv not found in MT5 run — skipping trade-by-trade.")

    # Final verdict
    all_pass = all(ok for ok, _ in checks)
    print("\n" + ("=" * 60))
    if all_pass:
        print("RESULT: PASS  — MT5 EA output matches Python golden within tolerance.")
        print("        Safe to proceed to shadow-week deployment.")
        sys.exit(0)
    else:
        fail_count = sum(1 for ok, _ in checks if not ok)
        print(f"RESULT: FAIL  — {fail_count} check(s) outside tolerance.")
        print("        Investigate FAIL lines above before deploying.")
        sys.exit(1)


if __name__ == "__main__":
    main()
