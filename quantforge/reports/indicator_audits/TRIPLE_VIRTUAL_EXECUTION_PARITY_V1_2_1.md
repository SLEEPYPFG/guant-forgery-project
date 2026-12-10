# Triple SR V1.2.1 — MT5 virtual execution parity result

## Evidence

User ran `QF_Triple_SR_V1_2_1_VirtualBackfill.mq5` over the broker date range. Experts output:

- 9,989 broker M5 bars;
- 156 candidate signals;
- 142 virtual entries;
- 142 virtual exits;
- 14 virtual rejections (active position or same-bar-exit guard);
- 7 rollover-flat exits;
- no orders sent.

The changed counts from V1.2 (143 entries/exits, 13 rejections, 8 rollover exits) confirm the V1.2.1 no-same-bar-reentry guard is active; this is not a duplicate replay.

## Trade-by-trade comparison with corrected Python V1.2 reference

| Check | Result |
|---|---:|
| Python virtual entries/exits | 142 / 142 |
| MT5 virtual entries/exits | 142 / 142 |
| Matching entry timestamps | **142 / 142** |
| Matching exit timestamps | **142 / 142** |
| P&L matches within $0.01 | **141 / 142** |
| Maximum P&L difference | $0.1035 |
| MT5-only / Python-only virtual trades | 0 / 0 |

Exit labels differ cosmetically (`STOP` versus Python `stop` / `stop_tie`), but timestamps and capped-stop prices match. The MQL output uses `STOP` for conservative stop precedence whenever a stop is the selected outcome.

## Remaining difference

One trade differs by $0.1035, which equals the verified `.01` short triple-swap credit. The Python reference accrues it; the current MQL virtual backfill does not yet accrue swap on a residual rollover/gap path. This is a financing-ledger omission, not a signal or stop/runner discrepancy.

## Status

`VIRTUAL_ENTRY_AND_EXIT_PARITY_CONFIRMED; SWAP_ACCRUAL_COMPLETION_PENDING`

No order-capable EA is authorized. The next source revision adds verified point-mode swap accrual to the MT5 virtual ledger, then the monitor can start collecting current August virtual trade events.
