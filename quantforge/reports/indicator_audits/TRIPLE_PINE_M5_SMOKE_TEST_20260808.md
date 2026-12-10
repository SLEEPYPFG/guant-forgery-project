# Triple Single Runner — M5 TradingView smoke-test record

## External evidence received

The user supplied TradingView screenshots after switching the chart to **OANDA XAUUSD, M5**. The bottom-right chart timezone displayed is UTC+3:30. The on-chart parameter string confirms the original V1 defaults:

`.01 | 16 | 16 | 1 | 5 | 3 | 4 | 72 | 52 | 2 | 4 | 10 | 20 | 1.5`

The chart also contains several legacy indicators. They do not feed the QuantForge strategy code, but should be hidden/removed for clean signal-parity inspection.

## Observed tester slice

| Field | Observed |
|---|---:|
| Visible tester period | 2026-07-13 to 2026-08-08 |
| Closed trades | 58 |
| Profitable trades | 53.45% (31 / 58) |
| Net P&L | -$0.14 (-0.01%) |
| Gross profit / loss | $4.10 / $4.23 |
| Profit factor | 0.968 |
| Expected payoff | -$0.002 |
| Max drawdown | $1.07 (0.11%) |
| Average bars per trade | 28 |
| Average profit / loss | $0.13 / $0.16 |

## Honest interpretation

- **M5 selection and default parameters are now correct.**
- This is still not a validation result or a signal-parity pass.
- The shown short OANDA slice has a PF below 1.0, so it does **not** meet the research acceptance screen on its own. It must be retained as evidence, not explained away.
- It cannot yet be compared directly with the internal LiteFinance result because the internal supplied recent file ends on 2026-07-21 while this screenshot continues to 2026-08-08, and OANDA uses a different feed/contract/session structure.
- On the overlapping internal raw-data subperiod 2026-07-13 through 2026-07-21, the account-form Python run contained 20 closed trades, 65.0% WR and PF 3.21. That is **not** a claim that TradingView is wrong—the data sources, end dates and current Pine state gate are not yet matched. It establishes why timestamp-level reconciliation is necessary.

## Critical parity correction discovered

The compiled `Triple_QuantForge_SingleRunner_V1.pine` did not include the Python trace's one-entry-per-aligned-state gate. It could re-enter after an exit while the same state persisted. This is a logic mismatch, not an input change.

- V1 remains preserved as the compile/smoke-test artifact.
- `Triple_QuantForge_SingleRunner_V1_1.pine` adds only the missing state gate, matching the Python trace policy.
- A corresponding `V8_QuantForge_SingleRunner_V1_1.pine` was created so both tracks remain under the same implementation discipline.

## Next controlled test

1. Hide the legacy indicators so only `QF Triple Single Runner V1.1 — PAPER` is visible.
2. Set chart timezone to UTC, or explicitly record conversion from UTC+3:30.
3. Paste the V1.1 script; keep all displayed defaults unchanged.
4. Restrict the tester to **2026-07-13 through 2026-07-21** for the first exact overlap review.
5. Do not adjust filters, stops, or trail settings in response to the result.
6. Send the Strategy Tester summary and, if possible, 5 visible trade timestamps/directions. Those are enough to begin trace matching.

Status: `M5_COMPILES_AND_RUNS; V1_1_SIGNAL_GATE_PARITY_TEST_REQUIRED`.
