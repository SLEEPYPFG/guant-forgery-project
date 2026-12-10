# CHAMPION corrected-H1 deep scan

## Input handling
MSI, macro and TIA feature values are released only after their H1 source candles close. The historical default/Certified profile is not used.

## Execution matrix on all corrected H1 features

| Profile | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|
| Single 16/16 | -0.53% | 9.90% | 35.6% | 0.81 | 6.9 |
| 20/80 16/16 delay5 | 1.08% | 3.86% | 47.5% | 1.46 | 6.9 |
| 30/70 20/40 delay5 | -0.01% | 8.12% | 39.8% | 0.99 | 6.9 |

## Decision
`REJECTED_AS_PRIMARY; MTF_COMPONENTS_ARCHIVED`

The all-feature corrected MTF conjunction is sparse (6.9 TPM) and cannot meet the 10% monthly objective. Barbell execution improves PF but cannot rescue trade frequency or net return. This confirms that prior CHAMPION performance cannot be carried forward without the invalid timing/default assumptions.

Individual MTF component findings remain recorded, but no corrected MSI/macro/TIA conjunction is promoted.
