# Triple Single Runner V1 — TradingView smoke-test record

## Evidence received

User supplied TradingView Strategy Tester screenshots on 2026-08-08.

## What passed

- `QF Triple Single Runner V1 — PAPER` compiled and executed in TradingView.
- The script generated historical orders and one open position, so the Pine state/order paths are functioning at a basic smoke-test level.
- The user reports real-time tick recalculation was **off**. That is correct for the QuantForge causal protocol: signals are decided on a completed bar and the strategy uses normal next-bar order processing.

## Environment shown in screenshots

| Field | Observed |
|---|---|
| Chart vendor/symbol | OANDA `XAUUSD` / Gold Spot-U.S. Dollar |
| Chart timeframe | **15 minutes** |
| Visible tester period | 2026-05-01 to 2026-08-08 |
| Initial capital | $1,000 |
| Tester total closed trades | 261 |
| Tester profitable trades | 51.34% (134/261) |
| Tester profit factor | 1.097 |
| Tester total P&L | +$2.04 / +0.20% |
| Tester maximum drawdown | $1.94 / 0.19% |
| Open trades shown | 1 |

## Interpretation

This is a **compile/execution smoke result only**. It must not be compared with QuantForge historical metrics or treated as validation because it differs from the frozen research environment in at least these material ways:

1. **M15 was used; the candidate is M5-only.** The Triple movement, ATR extension, state changes, holding-bar cap and order frequency all change materially on M15.
2. **OANDA is not the supplied LiteFinance MT5 feed.** Different candles, sessions, spreads, symbol specifications and timestamps can change signals and fills.
3. TradingView tester tick/slippage/cost conventions are not yet calibrated to the LiteFinance terminal metadata.
4. The shown date range is not a controlled canonical-trace comparison range.

The low dollar P&L/low drawdown shown by the tester is therefore not an error conclusion and not a quality conclusion. It is expected that a fixed `.01` TradingView contract representation on a different feed/timeframe will show values unlike the MT5-based research ledger.

## Correct next controlled Pine check

1. Keep `calc_on_every_tick`/real-time recalculation off and do not turn on bar-magnifier or intrabar-fill features for this causal check.
2. Change chart to **5 minutes**, standard candles.
3. Keep every script input at its V1 default; do not optimize settings.
4. Set chart timezone to UTC or record the chart timezone explicitly.
5. Prefer a period overlapping the supplied recent raw data: 2026-06-01 through 2026-07-21.
6. Save a screenshot of the strategy inputs and the top Strategy Tester summary.
7. For forward parity, create the V1 long/short alerts and record the next 20 alert timestamps in UTC. Performance figures are secondary at this stage.

## Status

`PINE_COMPILES_AND_RUNS — TIMEFRAME/FEED PARITY PENDING`
