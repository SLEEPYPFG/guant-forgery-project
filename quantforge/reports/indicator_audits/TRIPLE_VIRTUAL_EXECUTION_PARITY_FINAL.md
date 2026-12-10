# Triple SR V1.2.2 — final broker virtual-execution parity

## Verified MT5 replay

User ran the V1.2.2 read-only virtual backfill. It is not a duplicate of V1.2.1: the resulting ledger includes `VIRTUAL_SWAP` events across the Friday-to-Monday calendar gap, including cumulative short swap credit `+$0.1035`.

Experts summary:

- 9,989 broker M5 bars;
- 156 candidate signals;
- 142 virtual entries;
- 142 virtual exits;
- 14 rejections;
- 7 rollover-flat exits;
- no broker orders.

## Final reconciliation with Python reference

| Check | Result |
|---|---:|
| Entry count, Python / MT5 | 142 / 142 |
| Exit count, Python / MT5 | 142 / 142 |
| Exact entry timestamps | **142 / 142** |
| Exact exit timestamps | **142 / 142** |
| P&L differences <= $0.01 | **142 / 142** |
| Largest P&L difference | $0.005 (rounding) |
| Python-only or MT5-only virtual trades | 0 / 0 |

## Status

`TRIPLE_SIGNAL_AND_VIRTUAL_EXECUTION_PARITY_CONFIRMED`

This confirms the broker-candle virtual model is consistent with the Python reference under the declared synthetic spread/slippage, commission and swap assumptions. It still does not validate actual broker fills or authorize real/demo orders.

## Next stage

Start a frozen **four-week read-only virtual observation** from current broker bars, with periodic historical backfill after laptop downtime. In parallel, rebuild V8 under the corrected UTC+3 raw timestamp convention and give it the same parity treatment.
