# M5 V2 A — first causal research result

## Method
- Data: supplied `GOLD m5.txt`, 100,022 validated M5 bars (2025-01-22 to 2026-06-23).
- Signal decision: all conditions read from completed bar *t-1*; paper entry is at open *t*.
- Execution: explicit 0.30 price-unit spread, 0.10 adverse slippage, 5 USD/lot commission, fixed 0.5% risk, ATR-based stop/target in the canonical paper broker.
- Intrabar tie rule: if a stop and target can both be touched in one candle, stop is assumed first.
- Result is **not** claimed to reproduce the Pine dashboard statistics, because the supplied Pine script is an indicator and does not implement its advertised order-management model.

## Results

| Variant | Signals | Closed trades | Return | Max DD | Win rate | PF | Causality mutation |
|---|---:|---:|---:|---:|---:|---:|---|
| HalfTrend 2 only | 5,074 | 869 | +2.50% | 20.37% | 35.1% | 1.01 | Pass |
| HT2 + ADX + CHOP + Movement | 3,632 | 553 | -10.85% | 20.03% | 33.1% | 0.94 | Pass |
| Full supplied set, including Donchian proxy | 1,624 | 538 | -16.13% | 20.10% | 33.1% | 0.90 | Pass |
| HT2 + ADX + CHOP, no movement | 4,406 | 781 | -13.99% | 20.20% | 33.8% | 0.94 | Pass |

## Decision
**Do not promote M5 V2 A as supplied.** Under a causal next-bar, cost-aware paper execution model, its additional filters reduce frequency and worsen the test result versus HalfTrend alone. The HalfTrend-only variant is only marginally positive and breaches the 20% drawdown threshold; it is also not a deployable candidate.

## Next technical work
1. Translate the exact Pine HalfTrend state behavior into a parity fixture using known signal timestamps.
2. Rebuild the intended order-management rules separately; the supplied indicator does not implement them.
3. Replace the Donchian proxy with actual pivot-zone S/R only if that is the intended signal.
4. Compare against the post-MSI-fix Project 3 baseline, not against hard-coded dashboard claims.
