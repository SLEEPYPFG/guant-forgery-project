# Triple SR V1.2 historical MT5 signal-backfill audit

## Purpose

`QF_Triple_SR_V1_2_HistoricalBackfill.mq5` scans already-downloaded LiteFinance `XAUUSD_o` M5 bars and reconstructs Triple V1.2 **candidate events** without waiting for future candles or keeping a laptop online.

It is an MQL5 **Script**, not an order executor. It contains no trade API.

## Important meaning of output

- `ENTRY_CANDIDATE`: signal stream event eligible at the listed M5 bar open, based only on its prior fully closed bar.
- `ROLLOVER_ENTRY_BLOCKED`: a candidate that V1.2 suppresses at broker server 23:55 / UTC 20:55.
- Candidates are signal events, not proof that an execution engine would enter: a future executor also enforces one active position, stops, runner state and time exits.

## Run now

1. Press **F4** in MT5 and create a new **Script**.
2. Paste `QF_Triple_SR_V1_2_HistoricalBackfill.mq5` and compile.
3. Drag it from Navigator → Scripts to the open `XAUUSD_o` M5 chart.
4. Leave all defaults unchanged:
   - 3,000 bars;
   - server offset `3`;
   - all Triple V1.2 settings;
   - CSV filename unchanged.
5. Click **OK**.
6. Open the **Experts** tab and screenshot the last `QF_TRIPLE_BACKFILL` lines.

## Output file

The full broker-candle candidate stream is created at:

`MQL5/Files/QF_Triple_SR_V1_2_HistoricalBackfill.csv`

The first immediate review only needs the Experts screenshot. The full CSV can later be copied/exported for automated Python reconciliation.

## Safety

No Buy/Sell button, AutoTrading setting, broker order, or continuous connection is required. The script reads historical candles, writes a CSV, prints a summary and exits.
