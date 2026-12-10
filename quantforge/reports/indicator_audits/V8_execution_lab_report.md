# V8 execution laboratory — first deep order-management scan

## Scope
The V8 causal entry stream was held constant while exit/position structures changed. All profiles use fixed 0.5% initial-equity risk, a total risk budget across both barbell units, spread 0.30, slippage 0.10, commission 5/lot, stop-first ties and non-retroactive trail updates.

## Execution matrix

| Profile | Trades | Return | Max DD | WR | PF |
|---|---:|---:|---:|---:|---:|
| Single unit, SL20 / TP40 | 1,923 | -5.57% | 26.65% | 34.0% | 0.98 |
| Barbell 20/80, SL24 / TP36, delay 7 | 2,003 | +105.56% | 9.07% | 35.9% | 1.40 |
| Barbell 20/80, SL8 / TP8, immediate trail | 3,161 | +371.21% | 6.55% | 45.4% | 1.47 |
| Barbell 30/70, SL20 / TP40, delay 5 | 2,035 | +106.79% | 12.17% | 35.7% | 1.33 |
| Barbell 50/50, SL20 / TP40, delay 5 | 2,035 | +74.28% | 12.66% | 35.7% | 1.23 |
| Single unit, capped ATR 2R | 2,338 | -18.19% | 41.97% | 31.6% | 0.97 |

## Cost stress: immediate 8/8 barbell

| Friction multiplier | Return | Max DD | WR | PF |
|---:|---:|---:|---:|---:|
| 1x | +371.21% | 6.55% | 45.4% | 1.47 |
| 2x | +274.14% | 11.07% | 43.7% | 1.33 |
| 3x | +174.18% | 26.84% | 42.1% | 1.19 |
| 5x | -14.67% | 99.74% | 39.4% | 0.99 |

## Recent non-overlap holdout
The separate XAUUSD M5 file overlaps historic M5 data through 2026-06-23. The pure new portion was restricted to 2026-06-23 01:15 through 2026-07-21 13:55.

| Trades | Return | Max DD | WR | PF | Caveat |
|---:|---:|---:|---:|---:|---|
| 214 | +37.74% | 4.67% | 50.9% | 1.77 | One position remains open at end; short period only |

## Interpretation
1. In this specific reproduction, **execution design dominates entry design**: barbell profiles outperform the same entries with a single fixed target.
2. The 8/8 immediate profile has the strongest raw result but has 3,161 trades and fails the 3x-friction drawdown criterion. It is not eligible for deployment.
3. The 24/36 delayed profile has lower frequency and better apparent friction margin, but does not meet the requested 55% win-rate target.
4. Neither profile is promoted. The raw returns may still be inflated by source-signal parity uncertainty, gap handling, and lack of exact LiteFinance fill data.
5. The holdout is encouraging but too short and still below the requested 55% win-rate target.

## Next test
Use the same V8 entries with a constrained middle profile and actual observed spread-point conversion; then require a fully closed end-of-sample position and two non-overlapping holdout windows.
