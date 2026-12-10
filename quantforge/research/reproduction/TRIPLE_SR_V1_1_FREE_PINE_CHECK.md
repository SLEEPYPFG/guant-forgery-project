# Triple SR V1.1 — free TradingView manual parity check

No paid TradingView export or date-range control is required.

## Current external smoke-test status

The user compiled and ran `Triple_QuantForge_SingleRunner_V1_1` on **OANDA XAUUSD M5 with UTC display**. In the visible 2026-07-13 to 2026-08-08 tester slice it showed:

- 55 closed trades;
- 56.36% profitable;
- PF 1.092;
- +$0.34 net P&L;
- $0.63 maximum tester drawdown.

This is an OANDA smoke result only—not a LiteFinance performance validation. It confirms the V1.1 strategy executes and that the one-entry-per-state gate reduced the V1 58 trades to 55.

## Canonical comparison files

- Full MT5-derived historical V1.1 trace: `reports/indicator_audits/TRIPLE_SR_V1_1_signal_trace_historical.csv`
- Recent supplied XAUUSD M5 trace: `reports/indicator_audits/TRIPLE_SR_V1_1_signal_trace_recent.csv`
- Ten-row free manual sample: `reports/indicator_audits/TRIPLE_SR_V1_1_manual_pine_sample_20260713_20260721.csv`

## How to check five rows manually

1. Keep the TradingView chart at **OANDA XAUUSD, M5, UTC, standard candles**.
2. Hide the legacy indicators temporarily. Only the V1.1 strategy should be visible, so old arrows do not get mistaken for V1.1 signals.
3. Scroll/zoom to the following UTC entry-eligible timestamps. This only requires chart history, not a paid data export:

| UTC timestamp | Expected direction |
|---|---|
| 2026-07-13 04:05 | Short |
| 2026-07-13 05:00 | Short |
| 2026-07-13 09:05 | Short |
| 2026-07-13 16:55 | Short |
| 2026-07-14 03:10 | Short |

4. At each timestamp, note whether the V1.1 strategy shows the matching `S`/short entry decision on that bar or the immediate next executable bar. The canonical timestamp is the decision-bar close / next M5-entry-open boundary.
5. Record `MATCH`, `MISMATCH`, or `FEED_DIFFERENCE_UNCLEAR` in `adapters/mt5/TRIPLE_alert_parity_template.csv`.

## How to interpret a mismatch

A mismatch on OANDA does not automatically mean a coding defect. Its M5 OHLC candles can differ from LiteFinance’s candles, which can change TIA/HT state or the extension filter near a threshold. Record it rather than changing inputs.

A stronger parity test starts once the LiteFinance MT5 symbol data and current closed M5 bars are available. Then the EA will use the broker feed directly.
