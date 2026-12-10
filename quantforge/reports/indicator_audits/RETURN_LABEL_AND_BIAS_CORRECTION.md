# Return-label and bias correction — Triple SR V1.2 virtual reference

## Correction

The prior virtual-execution report displayed `40.39% monthly net`. That label is too easy to misread and must **not** be interpreted as a forecast, a compounded monthly result, or an acceptance result.

The figure is:

`685.59% total fixed-lot simulated P&L / 16.9727 calendar months = 40.39% arithmetic average per month`

The simulation holds the `.01`-equivalent quantity fixed from the initial $1,000 reference rather than compounding/reinvesting position size. It is therefore a **historical fixed-lot arithmetic average**, not actual month-by-month account growth.

For context only, the mathematical geometric equivalent of the total curve is approximately 12.91% per month, but it is not an applicable account forecast because the simulation does not compound its lot size.

## Trade-count check

The figures are internally consistent:

- source period: 2025-01-22 07:35 UTC through 2026-06-22 22:10 UTC;
- duration: 516 days / 16.9727 30.4375-day months;
- closed virtual trades: 1,023;
- `1,023 / 16.9727 = 60.27` trades per month.

So 60 TPM and 1,023 trades are not contradictory.

## Bias status

This result is **not bias-free** and must not be promoted as such. Main remaining risks:

1. **In-sample selection bias:** the V1.2 gate ordering and rollover policy were refined after inspecting this historical corpus.
2. **Regime concentration:** the 2025–2026 gold trend/volatility environment may not recur.
3. **Execution-model uncertainty:** broker signal parity is confirmed, but broker fill/runner parity is not.
4. **Historical OHLC limitation:** stop-first treatment is conservative, but OHLC cannot reproduce all tick sequences.
5. **Data freshness:** the supplied raw P&L research ends in July; August currently has signals, not an execution ledger.

## Pure non-overlap holdout check after the correction

Using the raw-data boundary after the full historical source (2026-06-22 22:10 UTC after timezone normalization), the V1.2 account-form holdout covers 28.53 days through 2026-07-21 10:55 UTC:

| Measure | Result |
|---|---:|
| Signals / closed virtual trades | 83 / 75 |
| Total fixed-lot return | 34.64% |
| Arithmetic monthly-period rate | 36.96% |
| DD | 13.20% |
| WR | **44.0%** |
| PF | 1.54 |
| TPM | **80.0** |

This short holdout is positive, but it fails the user's balanced WR floor (44.0% <45%) and frequency ceiling (80.0 >75 TPM). It therefore reinforces the research-only status.

## Correct interpretation

- Signal parity: strong, broker-confirmed.
- Historical fixed-lot reference: useful diagnostic only.
- Expected 40% monthly: **not supported**.
- Live/demo authorization: **not granted**.

All future reporting will label this field `average_monthly_fixed_lot_return_pct` and will separately show total return, period length, trade count, pure holdout and forward/demo evidence.
