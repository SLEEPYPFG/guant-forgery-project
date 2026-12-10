# V8 V1.2 — UTC+3 correction and broker-calibrated recalibration

## Why this rerun was necessary

Unlike Triple, V8 has a time-dependent clock blackout. The original raw MT5 export timestamps were treated as UTC even though terminal evidence proves they are broker server UTC+3. The old V8 clock results therefore cannot be carried forward as deployment evidence.

This rerun normalizes raw timestamps to UTC, applies the V8 blackout in true UTC, places quality before the regime latch, and uses the same broker commission/swap/rollover-flat account form as Triple.

## Result

| Source | Signals | Trades | Fixed-lot total return | Arithmetic monthly average | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Full supplied history | 2,930 | 1,662 | 368.11% | 21.69% | **18.95%** | 50.0% | **1.31** | **97.9** |
| Recent supplied source | 370 | 198 | 19.63% | 11.82% | **16.71%** | 45.5% | **1.13** | **119.3** |

All return labels are fixed-lot historical arithmetic diagnostics, not forecasts or compounded growth.

## Decision

`V8_V1_2_REJECTED_FOR_CURRENT_BALANCED_PAPER_TRACK`

It fails the user’s balanced acceptance framework under the corrected timestamp/cost/account form:

- full-history DD exceeds 15%;
- PF is below 1.35;
- full and recent TPM substantially exceed 75;
- recent DD exceeds 15%;
- recent PF is below 1.20.

This is not evidence that every V8 component is useless. The HalfTrend/ADX/CHOP/movement ideas remain archived research utilities. But V8 should not consume the next paper-monitoring cycle and should not be stacked with Triple.

## Consequence

Triple V1.2.2 is the sole active **read-only virtual observation** candidate. It is still not approved to place demo orders because its fresh holdout frequency/WR remain outside the balanced target. V8 is retained as an archived component until a separately predeclared, low-frequency redesign is justified.
