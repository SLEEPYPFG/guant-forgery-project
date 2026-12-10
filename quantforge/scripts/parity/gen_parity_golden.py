"""Generate golden-reference CSVs for V1.2.3 parity testing.

Outputs (to reports/parity_golden/):
  GOLDEN_Signals.csv    every trade the Python engine took on the 17-month
                        window, under the BASE scenario:
                          spread=$0.35, slip=$0.03, commission=$10/lot RT,
                          V1.2.3 Full Stack (A=2x/B=0/C=1x, 1.6% base,
                          90-day 75/25 WD, CB @ 80%).
  GOLDEN_Periods.csv    period (quarterly WD) rows
  GOLDEN_Equity.csv     per-bar cash/mtm/period
  GOLDEN_Summary.json   aggregate stats with tight parity tolerances

The MT5 StrategyTester must produce a matching Ledger/Periods/Equity set
that compare_parity.py grades against these.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.canonical_runs import run_triple_v1_2_3_fullstack  # noqa: E402
from core.execution_lab import CostModel  # noqa: E402
from core.data import load_ohlc  # noqa: E402
from core.litefinance_mock import LiteFinanceMockProfile  # noqa: E402
from core.money_management import PeriodicWithdrawalConfig  # noqa: E402


SCENARIOS = {
    # BEST:  tight spread, zero adverse slip (ideal ECN conditions)
    "BEST":  dict(spread=0.20, slippage=0.00),
    # BASE:  LiteFinance median observed (our reference)
    "BASE":  dict(spread=0.35, slippage=0.03),
    # MID:   elevated spread + mild slip (news / session overlap)
    "MID":   dict(spread=0.50, slippage=0.10),
    # WORST: envelope (spread blowout + heavy adverse slip, stress bound)
    "WORST": dict(spread=0.65, slippage=0.30),
}


def build_costs(scenario: str) -> CostModel:
    base = LiteFinanceMockProfile().costs()
    sc = SCENARIOS[scenario]
    return CostModel(
        spread=sc["spread"],
        slippage=sc["slippage"],
        commission_per_lot=base.commission_per_lot,
        contract_size=base.contract_size,
        point_size=base.point_size,
        tick_size=base.tick_size,
        tick_value_per_lot=base.tick_value_per_lot,
        swap_long_points_per_lot=base.swap_long_points_per_lot,
        swap_short_points_per_lot=base.swap_short_points_per_lot,
        rollover_utc_hour=base.rollover_utc_hour,
        rollover_utc_minute=base.rollover_utc_minute,
        server_utc_offset_hours=base.server_utc_offset_hours,
        triple_swap_server_weekday=base.triple_swap_server_weekday,
    )


def to_srv(t) -> str:
    """UTC time -> UTC+3 server 'YYYY.MM.DD HH:MM' (matching MT5 server timestamps)."""
    if isinstance(t, pd.Timestamp):
        if t.tzinfo is not None:
            t = t.tz_convert("UTC").tz_localize(None)
    return (t + pd.Timedelta(hours=3)).strftime("%Y.%m.%d %H:%M")


def main():
    # CP-C-021: output dir and broker lot quantization are now parameterised.
    # Defaults reproduce the historical frozen golden bit-identically.
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "reports" / "parity_golden"),
                    help="output directory (default: the frozen golden set)")
    ap.add_argument("--lot-step", type=float, default=None,
                    help="broker lot step, e.g. 0.01. Omit for continuous lots (legacy).")
    ap.add_argument("--lot-round", default="round", choices=["round", "floor"])
    ap.add_argument("--max-lot", type=float, default=None)
    args = ap.parse_args()

    mm_cfg = None
    if args.lot_step:
        mm_cfg = PeriodicWithdrawalConfig(lot_step=args.lot_step,
                                          lot_round=args.lot_round,
                                          max_lot=args.max_lot)
        print(f"Lot quantization ACTIVE: step={args.lot_step} rule={args.lot_round} cap={args.max_lot}")
    else:
        print("Lot quantization OFF (continuous lots — legacy canonical behaviour)")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    df, meta = load_ohlc(ROOT / "data" / "raw" / "GOLD m5.txt")
    print(f"Loaded {len(df)} bars  {df.time.iloc[0]} -> {df.time.iloc[-1]}")

    # Convert to UTC-naive for internal math (load_ohlc returns tz-aware UTC)
    if df.time.dt.tz is not None:
        df["time"] = df.time.dt.tz_convert("UTC").dt.tz_localize(None)

    # Window is exactly the full data set — no clipping needed.
    print(f"Window {to_srv(df.time.iloc[0])} -> {to_srv(df.time.iloc[-1])} (server UTC+3), {len(df)} bars")

    for scenario in ("BEST", "BASE", "MID", "WORST"):
        costs = build_costs(scenario)
        print(f"\n=== Running scenario {scenario} spread=${costs.spread} slip=${costs.slippage} ===")
        res = run_triple_v1_2_3_fullstack(
            df, preset="full", costs=costs, initial_equity=1000.0, server_utc_offset_hours=3,
            mm_cfg=mm_cfg,
        )

        led = res.ledger.copy()
        wds = res.withdrawals.copy()
        eq = res.equity_curve.copy()
        s = res.summary
        # Print summary keys for debugging
        print("  summary keys:", sorted(s.keys()))
        print("  sample ledger cols:", list(led.columns))
        print("  first ledger rows:")
        print(led.head(3).to_string())

        # Count Tier-B blocked signals: signals where tier==2 got blocked (no trade)
        sig = res.signals
        n_signals = int((sig["exec_signal"] != 0).sum())
        tier_b_signals = int(((sig["exec_signal"] != 0) & (sig["tier"] == 2)).sum())

        # Reformat ledger columns to match MT5 CSV schema
        led_out = pd.DataFrame({
            "trade_idx": np.arange(1, len(led) + 1),
            "entry_time": led["entry_time"].apply(to_srv),
            "exit_time": led["exit_time"].apply(to_srv),
            "side": led["side"].map({1: "LONG", -1: "SHORT"}),
            "tier": led["tier"].astype(int),
            "bars": led["bars"].astype(int),
            "reason": led["reason"],
            "period": led["period"].astype(int),
            "pnl": led["pnl"].round(2),
        })
        if "lots" in led.columns:
            led_out.insert(5, "lots", led["lots"].round(2))

        # Periods
        wds_out = pd.DataFrame({
            "period_idx": wds["period"].astype(int),
            "time": wds["time"].apply(to_srv),
            "start": wds["start"].round(2),
            "pre_wd": wds["pre_wd"].round(2),
            "profit": wds["profit"].round(2),
            "wd": wds["wd"].round(2),
            "ret": wds["ret"].round(2),
            "next": wds["next"].round(2),
            "pmdd_pct": wds["pmdd"].round(2),
            "circuit_brake": wds["circuit_brake"].map({True: "BROKEN", False: "ok"}),
        })

        # Equity (sample every closed-trade row plus last bar to keep file size manageable;
        # the MT5 StrategyTester writes every bar, so compare at trade-event times.)
        eq_out = pd.DataFrame({
            "time": eq["time"].apply(to_srv),
            "cash": eq["cash"].round(2),
            "mtm": eq["mtm"].round(2),
            "period": eq["period"].astype(int),
        })

        # Net = total_withdrawn + final_cash - initial
        net_pnl = s["total_withdrawn"] + s["final_balance"] - 1000.0
        sd = {
            "scenario": scenario,
            "spread": costs.spread,
            "slippage": costs.slippage,
            "bars": int(len(df)),
            "first_bar_server": to_srv(df.time.iloc[0]),
            "last_bar_server": to_srv(df.time.iloc[-1]),
            "initial_equity": 1000.0,
            "trades": int(s["trades"]),
            "wins": int(s["wins"]),
            "losses": int(s["losses"]),
            "win_rate_pct": round(s["win_rate_pct"], 2),
            "profit_factor": round(s["profit_factor"], 3),
            "net_pnl_after_wd": round(net_pnl, 2),
            "total_withdrawn": round(s["total_withdrawn"], 2),
            "final_cash": round(s["final_balance"], 2),
            "max_drawdown_pct": round(s["max_drawdown_pct"], 2),
            "max_drawdown_dollar": round(float(eq.groupby("period")["mtm"].apply(lambda x: (x.cummax()-x).max()).max()), 2) if "period" in eq.columns else 0.0,
            # Tier breakdown
            "tier_a_trades": int((led.tier == 1).sum()),
            "tier_b_blocked_signals": tier_b_signals,
            "tier_c_trades": int((led.tier == 3).sum()),
            # Exit-reason breakdown
            "exit_stop": int((led.reason == "stop").sum()),
            "exit_stop_tie": int((led.reason == "stop_tie").sum()),
            "exit_rollover": int((led.reason == "rollover_flat").sum()),
            "exit_time": int((led.reason == "time").sum()),
            "exit_period_close": int((led.reason == "period_close").sum()),
            "exit_eod": int((led.reason == "eod").sum()),
            # Parity tolerances: tight on BASE, looser on stress scenarios
            # (stress scenarios are reference points, not bit-exact parity targets)
            "tolerances": {
                "trades_max_delta": (0 if scenario == "BASE" else 5),
                "win_rate_pct_max_pp": (1.0 if scenario == "BASE" else 2.0),
                "profit_factor_max_rel": (0.05 if scenario == "BASE" else 0.08),
                "net_pnl_max_rel": (0.05 if scenario == "BASE" else 0.10),
                "max_dd_pct_max_pp": 2.0,
                "exit_reason_mismatch_max": (3 if scenario == "BASE" else 8),
                "trade_pnl_max_abs": (0.50 if scenario == "BASE" else 1.50),
                "trade_time_max_bars": 1,
            },
        }

        base = out / scenario
        base.mkdir(exist_ok=True)
        led_out.to_csv(base / "GOLDEN_Ledger.csv", index=False)
        wds_out.to_csv(base / "GOLDEN_Periods.csv", index=False)
        eq_out.to_csv(base / "GOLDEN_Equity.csv", index=False)
        with open(base / "GOLDEN_Summary.json", "w") as f:
            json.dump(sd, f, indent=2)

        # Also print short digest
        print(f"  trades={sd['trades']} WR={sd['win_rate_pct']}% PF={sd['profit_factor']} "
              f"net=${sd['net_pnl_after_wd']} WD=${sd['total_withdrawn']} final=${sd['final_cash']} "
              f"DD={sd['max_drawdown_pct']}%")
        print(f"  tier counts  A={sd['tier_a_trades']} (B blocked={sd['tier_b_blocked_signals']})  C={sd['tier_c_trades']}")
        print(f"  exits  stop={sd['exit_stop']} tie={sd['exit_stop_tie']} roll={sd['exit_rollover']} "
              f"time={sd['exit_time']} period_close={sd['exit_period_close']} eod={sd['exit_eod']}")

    print(f"\nGolden references written to {out}")


if __name__ == "__main__":
    main()
