# Triple SR V1.2 — LiteFinance MT5 broker-feed parity reconciliation

> **Superseded for signal-status purposes:** this preliminary report used the old post-state quality-filter Python trace. The corrected final reconciliation is `TRIPLE_MT5_BROKER_PARITY_V1_2_FINAL.md`, which confirms 156/156 signal matches.


## Evidence used

- User-run MT5 date-range backfill: `QF_Triple_SR_V1_2_DateRangeBackfill.csv`
- Broker symbol: `XAUUSD_o`, M5
- Requested terminal range: 2026-06-01 04:00 to 2026-07-21 17:00 server time
- Python candidate source: supplied recent LiteFinance XAUUSD M5 raw data

## Critical timestamp correction discovered

The supplied raw MT5 timestamps were originally parsed as UTC, but the broker audit proves the source uses **LiteFinance server time, UTC+3**. For direct reconciliation, canonical raw timestamps were normalized by subtracting three hours.

Original trace is preserved. Corrected trace:

`reports/indicator_audits/TRIPLE_SR_V1_1_signal_trace_recent_utc_corrected.csv`

This correction affects timestamp/session interpretation, not the candle-price computations. It is especially material for V8 because its clock blackout is time-dependent; V8 must be rerun under the corrected timestamp convention before broker parity is claimed.

## Reconciliation result

| Measure | Result |
|---|---:|
| Python Triple candidate events | 127 |
| MT5 broker candidate events | 156 |
| Exact UTC timestamp + direction matches | **127** |
| Same-time opposite-direction events | **0** |
| Python-only events | **0** |
| MT5-only events | **29** |
| Python recall in MT5 stream | **100.0%** |
| MT5 precision relative to Python stream | 81.41% |

The matching feature values are extremely close:

- TIA extension maximum absolute difference: 0.000291 ATR
- Body/ATR maximum absolute difference: 0.00000051
- Movement/ATR maximum absolute difference: 0.00000118

## Honest status

`PARTIAL_PARITY — NOT EXECUTION-APPROVED`

This is strong evidence that the core candle calculations, TIA, HalfTrend states and timestamp normalization are substantially aligned: every Python candidate appears at the same UTC time and direction in the MT5 broker backfill.

But the MT5 implementation emits **29 extra candidate events**. The candidate stream is not yet identical, so no order-capable EA will be created from it.

## Next debugging target

The extra MT5 events must be classified before any promotion. The most likely remaining area is entry-state bookkeeping around aligned-state resets and source-window initialization—not price-feature calculation, because matched feature values agree almost exactly.

The next artifact will be a compact MT5 state-debug backfill for only the 29 extra timestamps, exporting HT2/HT4 state, TIA condition and state-gate flags. It will remain read-only.
