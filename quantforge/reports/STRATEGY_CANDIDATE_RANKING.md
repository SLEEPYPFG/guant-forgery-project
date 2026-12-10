# Strategy candidate ranking — post deep scans

## Rule
Do not run V8 and Triple simultaneously on the same XAUUSD account. They trade the same market and their signal/trade correlations are not yet measured; combining them would double correlated risk rather than diversify it.

## Candidates compared under LiteFinance mock baseline

| Candidate | Monthly net | DD | WR | PF | TPM | Forward pass | Current status |
|---|---:|---:|---:|---:|---:|---:|---|
| **Triple chart-TF TIA + dual HT** | 19.23% | 5.67% | 50.9% | 1.77 | 71.3 | 80% | Strong research candidate |
| **V8 no-churn quality runner** | 12.58% | 8.38% | 50.3% | 1.58 | 64.7 | 80% | Strong research candidate |
| M15A 8/8 barbell | 7.50% | 6.27% | 49.2% | 1.53 | 37.6 | 62.5% | Archive component |
| M15B breakout only | 6.54% | 9.80% | 47.8% | 1.56 | 30.4 | 43.75% | Archive component |
| M5 V2 A quality profile | 10.88% | 7.59% | 44.6% | 1.47 | 66.9 | 60% | Archive component |
| Corrected CHAMPION MTF | 1.08% | 3.86% | 47.5% | 1.46 | 6.9 | n/a | Rejected as primary |
| M5 V2 B/C | 2.36% | 16.47% | 44.4% | 1.19 | 29.5 | n/a | Rejected |

## Interpretation
- Triple has the strongest historical risk-adjusted figures, but MTF variant is still excluded and source/Pine parity must be completed.
- V8 has a cleaner source trace and account-specific single-unit route, but lower raw historical metrics.
- The two candidates should be paper-tested sequentially, not traded together.

## Paper-demo priority
1. V8 no-churn: easier parity path, LiteFinance account adaptation exists.
2. Triple chart-timeframe only: requires one-piece strategy adapter and source trace before demo.

## Acceptance state
Neither is live eligible. Both require broker metadata verification, Pine trace comparison and four weeks of demo reconciliation.
