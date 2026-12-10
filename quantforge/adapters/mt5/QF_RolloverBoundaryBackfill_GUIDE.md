# Immediate historical rollover check — no waiting needed

Compile `QF_RolloverBoundaryBackfill.mq5` as an MT5 **Script** and drag it onto the existing `XAUUSD_o` M5 chart. Leave all defaults unchanged.

It scans already-downloaded broker M5 history and prints prior server `23:55` boundaries to the **Experts** tab, including their converted UTC time. It sends no orders.

Expected relationship from the verified server offset:

`server 23:55 = UTC 20:55 = Tehran 00:25`

Send a screenshot of lines beginning `QF_ROLLOVER_BACKFILL`. One historical boundary is enough to confirm the time conversion and the availability of the pre-rollover M5 bar.
