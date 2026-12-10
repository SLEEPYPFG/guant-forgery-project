# Triple Merged chart-timeframe deep scan

## Scope
This is the chart-timeframe TIA proxy plus dual HalfTrend and movement version. The optional MTF TIA has not been included because its higher-timeframe mapping requires a separate completed-H1 parity rebuild.

## Execution matrix

| Profile | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|
| Single 8/8 | 2.61% | 42.55% | 19.5% | 1.07 | 67.2 |
| 20/80 8/8 immediate | 20.71% | 10.07% | 47.1% | 1.66 | 79.1 |
| **20/80 16/16 delay5** | **19.23%** | **5.67%** | **50.9%** | **1.77** | **71.3** |
| 30/70 20/40 delay5 | 13.03% | 7.15% | 42.5% | 1.64 | 54.7 |

## LiteFinance-style stress

| Cost | Monthly net | DD | WR | PF | TPM |
|---:|---:|---:|---:|---:|---:|
| 1x | 19.23% | 5.67% | 50.9% | 1.77 | 71.3 |
| 2x | 18.68% | 6.56% | 50.2% | 1.74 | 71.4 |
| 3x | 17.80% | 6.75% | 49.6% | 1.69 | 71.9 |

## Pure recent holdout
2026-06-23 to 2026-07-21: 93 closed trades, 25.90% monthly period rate, 3.95% DD, 48.4% WR, PF 1.70, 99.6 TPM.

## Locked forward windows
4/5 windows pass the preliminary quality gate (80%). June 2025 is weak at 1.22% monthly and PF 1.24. Later strong windows have 110–126 TPM, above the balanced ceiling.

## Decision
`STRONG_RESEARCH_CANDIDATE; MTF_VERSION_PENDING`

This chart-timeframe form outperforms current V8 in historical PF/DD and has the same preliminary forward pass rate. It meets the 10% historical target after the tested costs but is not paper-demo eligible yet because the current holdout frequency exceeds 75 TPM, the holdout WR is below 50%, and the higher-timeframe version is still unverified.
