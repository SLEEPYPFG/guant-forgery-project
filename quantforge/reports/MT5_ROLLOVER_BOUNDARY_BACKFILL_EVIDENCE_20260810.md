# MT5 XAUUSD_o rollover-boundary backfill evidence — 2026-08-10

## Evidence

User executed the read-only `QF_RolloverBoundaryBackfill.mq5` script on LiteFinance MT5 `XAUUSD_o` M5. The Experts output reported:

- `bars=3000`
- server offset configured as `UTC+3`
- `boundaries_found=11`
- no orders sent

Repeated observed mapping:

`server 23:55 = UTC 20:55`

## Session evidence

The script showed the next server bar after a normal rollover-boundary bar at approximately `01:05`, consistent with the terminal’s published quote/trade session break around server midnight.

It also showed:

- Friday `2026-08-07 23:55` server boundary;
- next loaded server bar `2026-08-10 01:05`;

which confirms the weekend gap in the actual broker history.

## Decision impact

This is sufficient evidence to use the following broker-time execution premise in V1.2 research:

- prevent any entry eligible at server `23:55` / UTC `20:55`;
- flatten an already-open position at that boundary before the server financing break;
- use the actual MT5 broker-session timing rather than a generic calendar assumption.

The eventual demo EA still must record actual swap debits/credits to validate the exact charge timing and amount. No trade has been sent in this evidence stage.

Status: `ROLLOVER_TIME_AND_SESSION_BOUNDARY_CONFIRMED_FROM_BROKER_HISTORY`.
