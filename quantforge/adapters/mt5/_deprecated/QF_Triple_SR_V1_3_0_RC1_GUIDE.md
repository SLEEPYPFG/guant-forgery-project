# QF Triple SR V1.3.0-RC1 Demo Executor — Guide

**STATUS: PROPOSED RESEARCH CANDIDATE. NOT FOR LIVE.**

## Default safety state

When you drop this EA on an XAUUSD_o M5 chart it **does nothing** until you explicitly:

1. Set `AllowDemoOrders = true`
2. Run it on a **DEMO** account (the EA refuses to start on a non-demo account when `InpAllowDemoOnly = true`, which is the default)
3. Ensure `InpKillSwitch = false` (default)

Defaults are `AllowDemoOrders=false`, `InpLots=0.01`, `InpMagic=23130`, `InpMaxPositions=1`.

## Changes vs V1.2.2 VirtualExecutionMonitor

| Parameter | V1.2.2 (frozen) | V1.3.0-RC1 |
|---|---|---|
| StopDistance | 16 pt | **12 pt** |
| ActivationDistance (TP) | 16 pt | **12 pt** |
| RunnerLock | 1 pt | 1 pt |
| TrailDelayBars | 5 | **12** |
| TrailTrigger | 3 pt | 3 pt |
| TrailStep | 4 pt | 4 pt |
| MaxHoldBars | 72 | **60** |
| Entry filter | none | **ER14 ≥ 0.20** |

ER14 = Kaufman Efficiency Ratio on 14 closed bars: `|close[i] - close[i+14]| / sum(|close[k+1]-close[k]| for k=i..i+13)`.
Values near 0 = chop (blocked); values near 0.20+ = directional (allowed). Threshold 0.20 retains ~75% of signals.

## Reconciliation workflow (before enabling any orders)

1. Attach EA to XAUUSD_o M5 on demo with `AllowDemoOrders=false`. Let it run for at least one full session.
2. Use the virtual monitor (V1.2.2 `QF_Triple_SR_V1_2_2_VirtualExecutionMonitor.mq5`) in parallel to confirm signal parity.
3. Export CSV of trades via the EA comment field and reconcile with `research/reconcile_demo_orders.py` (to be written when orders flow).
4. Compare virtual ledger against Python `run_triple_v1_3_rc1` over the same date range — PnL must match within $0.01/trade before order placement is permitted.

## Kill switch & circuit breakers

- `InpKillSwitch = true`: instantly disables new entries and leaves any open position untouched (use platform native close).
- `InpSpreadPriceMax = 0.50`: skip entries when quoted spread >50 points (pessimistic).
- `InpMaxPositions = 1`: hard cap of one open position.
- `InpRolloverFlat = true`: forced close at 20:55 UTC (server 23:55) BEFORE stop evaluation — matches Python parity order.
- Rollover/Asia block is handled naturally by the ER filter (chop is high at those times).

## Parity TODO

- HA-EMA52 is currently approximated with standard close-EMA52 in `TripleV12Signal`. For production parity the HalfTrend/TIA amplitude detection from `core/triple_v1_2.py` (and the V1.2.2 VirtualExecutionMonitor's full HalfTrend buffers) must be ported inline. This EA is a SCAFFOLD demonstrating the V1.3 exit + ER filter logic; signal parity requires the full HT/TIA implementation to match the Python golden ledger 100%.
