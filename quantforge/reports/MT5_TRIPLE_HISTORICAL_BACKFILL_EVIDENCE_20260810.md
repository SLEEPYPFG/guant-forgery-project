# Triple SR V1.2 MT5 historical backfill evidence — 2026-08-10

## External execution confirmed

User ran the read-only `QF_Triple_SR_V1_2_HistoricalBackfill.mq5` Script on LiteFinance MT5 `XAUUSD_o` M5. The Experts output confirms:

- `QF_TRIPLE_BACKFILL BEGIN symbol=XAUUSD_o bars=3000`
- multiple `ENTRY_CANDIDATE` rows with server time, UTC time, direction and extension;
- `QF_TRIPLE_BACKFILL END candidates=35 rollover_blocked=0 csv=QF_Triple_SR_V1_2_HistoricalBackfill.csv`
- output states read-only/no orders sent.

The separately attached `signal only test` EA remained in signal-only mode. Its presence does not alter the backfill script output.

## Initial observable event examples

The final printed candidate rows include broker-feed events in August 2026, for example:

- server 2026-08-06 04:20 / UTC 01:20, LONG;
- server 2026-08-06 06:20 / UTC 03:20, SHORT;
- server 2026-08-10 04:30 / UTC 01:30, SHORT.

These are candidate events, not broker trades.

## Next required artifact

The full generated CSV must be exported from the terminal’s `MQL5/Files/` folder and attached to QuantForge. It enables deterministic comparison of the LiteFinance broker-feed stream with the Python canonical implementation over their actual date overlap.

Status: `MT5_TRIPLE_BACKFILL_EXECUTED_SUCCESSFULLY; CSV_RECONCILIATION_PENDING`.
