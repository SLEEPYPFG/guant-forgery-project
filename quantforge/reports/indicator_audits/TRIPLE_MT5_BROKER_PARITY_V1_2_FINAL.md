# Triple SR V1.2 — final MT5 broker-feed signal parity result

## Result

**Exact signal parity is confirmed** over the user-run LiteFinance `XAUUSD_o` M5 date-range backfill.

| Measure | Result |
|---|---:|
| Python V1.2 candidate events | 156 |
| LiteFinance MT5 candidate events | 156 |
| Exact UTC timestamp + direction matches | **156 / 156** |
| Python-only events | **0** |
| MT5-only events | **0** |
| Same-time opposite direction | **0** |
| Match rate | **100%** |

The maximum absolute difference in matched TIA extension was 0.000291 ATR; mean difference was 0.00000191 ATR. This is small numerical initialization/precision variation, not a rule difference.

## Why the earlier preliminary reconciliation showed 29 MT5-only events

Two separate implementation/provenance defects were identified and corrected in the **new** V1.2 canonical trace; originals are preserved:

1. **Timestamp semantics:** supplied raw MT5 data timestamps are LiteFinance server time (UTC+3), not UTC. Canonical timestamps must subtract three hours.
2. **Quality gate ordering:** the older Python quality profile applied the TIA-extension filter after the one-entry-per-state stream had already marked a state as fired. Pine/MT5 correctly applies the extension test before marking that state as fired. The post-filtered Python trace therefore omitted 29 valid later candidates.

The MT5 output was not producing spurious events. The broker/Pine behavior exposed the Python sequencing defect.

## Canonical V1.2 artifacts

- MT5 broker backfill: user file `QF_Triple_SR_V1_2_DateRangeBackfill.csv`
- Corrected Python trace: `TRIPLE_SR_V1_2_signal_trace_recent_utc_corrected.csv`
- Machine result: `TRIPLE_MT5_BROKER_PARITY_V1_2_CORRECTED.json`

## Status

`SIGNAL_PARITY_MT5_CONFIRMED — EXECUTION PARITY / DEMO FILLS PENDING`

This confirms the **signal layer** only: broker candles, state logic, direction and time. It does not yet prove stop/runner execution, actual spread/slippage, commission debit, swap debit/credit, or live/demo profitability. No live-trading authorization is implied.
