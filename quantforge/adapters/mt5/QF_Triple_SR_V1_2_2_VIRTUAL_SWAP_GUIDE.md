# Triple SR V1.2.2 — virtual swap-accrual completion

## What changed from V1.2.1

Only virtual financing accounting changed:

- long swap: -89.136 points/lot/day;
- short swap: +3.45 points/lot/day;
- Wednesday triple multiplier;
- calendar-gap accrual when a position spans a broker rollover because no server-23:55 candle existed.

No signal, stop, runner, entry, timing, rollover-flat, or order logic changed.

## Which file to use

For immediate historical verification use:

`QF_Triple_SR_V1_2_2_VirtualBackfill.mq5`

For later fresh-bar virtual monitoring use:

`QF_Triple_SR_V1_2_2_VirtualExecutionMonitor.mq5`

Both are read-only and have no broker order API.

## Immediate replay

When convenient, compile the V1.2.2 **VirtualBackfill** Script, run it on `XAUUSD_o` M5 with defaults unchanged, and upload the overwritten:

`QF_Triple_SR_V1_2_VirtualBackfill.csv`

Expected effect: the one $0.1035 financing difference should disappear. No need to wait for a future candle.
