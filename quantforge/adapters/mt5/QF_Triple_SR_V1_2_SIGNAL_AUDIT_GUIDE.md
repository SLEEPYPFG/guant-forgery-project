# QF Triple SR V1.2 signal-only MT5 audit EA

## Safety boundary

`QF_Triple_SR_V1_2_SignalAuditEA.mq5` is **not a trading EA**. It contains no order-send, open, close, modify, or broker-trade API. It only reads completed `XAUUSD_o` M5 candles and writes signal-audit lines.

## What it does

On the opening of each new M5 bar it:

1. rebuilds the chart-timeframe TIA / HalfTrend 2 + 4 / movement / TIA-extension state from broker M5 history;
2. evaluates the **prior closed** bar only;
3. applies the one-entry-per-aligned-state gate used by Triple SR V1.1;
4. logs a possible entry candidate for the new bar, if present;
5. logs the broker rollover boundary at server 23:55 (UTC 20:55) for the proposed V1.2 flat policy.

It does **not** know or manage a real position. A future executor will apply the same signal core plus one-position, stop, runner and rollover-close state.

## Installation

1. In MT5, press **F4** to open MetaEditor.
2. Create a new Expert Advisor or save this file under `MQL5/Experts/` as `QF_Triple_SR_V1_2_SignalAuditEA.mq5`.
3. Paste the full QuantForge source and compile.
4. In MT5 Navigator → Expert Advisors, drag it onto the `XAUUSD_o` **M5** chart.
5. Keep defaults unchanged. The EA should print an INIT line confirming it is signal-only.

No Buy/Sell action is required. AutoTrading may remain off; the EA has no trading function.

## Output locations

- **Experts** tab: lines beginning `QF_TRIPLE_AUDIT`.
- CSV: `MQL5/Files/QF_Triple_SR_V1_2_SignalAudit.csv`.

Important logged fields:

- server M5 bar-open time;
- UTC-equivalent bar-open time (server UTC+3 converted to UTC);
- `ENTRY_CANDIDATE` direction and TIA extension;
- `ROLLOVER_FLAT_BOUNDARY` at server 23:55 / UTC 20:55.

## First evidence request

After it runs through at least one new M5 candle, send:

1. a screenshot of the Experts tab containing the `QF_TRIPLE_AUDIT INIT` line; and
2. any `ENTRY_CANDIDATE` or `ROLLOVER_FLAT_BOUNDARY` line that appears.

A compiler error should be sent verbatim with its line number. Do not alter strategy logic to work around it.
