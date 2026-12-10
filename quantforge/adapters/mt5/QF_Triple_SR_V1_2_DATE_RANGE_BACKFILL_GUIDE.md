# Triple SR V1.2 date-range MT5 historical backfill

## Why this variant exists

The count-based backfill scan returned only the terminal’s latest rolling M5 cache, beginning 2026-07-27. This variant requests the exact **broker server-time** range required for overlap with the supplied QuantForge raw data.

## Fixed default range

- From: **2026-06-01 04:00 server time**
- To: **2026-07-21 17:00 server time**

The terminal server is UTC+3, so this covers approximately:

- 2026-06-01 01:00 UTC
- through 2026-07-21 14:00 UTC

This intentionally overlaps the supplied `XAUUSD_o_M5` raw data.

## Run

1. In MetaEditor, create a new **Script** from `QF_Triple_SR_V1_2_DateRangeBackfill.mq5`.
2. Compile it.
3. Drag it to the open `XAUUSD_o` M5 chart.
4. Do not change any input.
5. MT5 may download the requested history briefly. Wait for the script to finish.
6. In Experts, verify the BEGIN line includes the displayed server date range and a bar count above 250.
7. Upload the new distinct file from `MQL5/Files/`:

`QF_Triple_SR_V1_2_DateRangeBackfill.csv`

## Safety

It is a one-shot, read-only script. It contains no order API and never sends, changes or closes a trade.
