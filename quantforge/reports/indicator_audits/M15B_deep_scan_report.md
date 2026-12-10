# M15B Bollinger/EMA deep scan

## Execution matrix

| Exit profile | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|
| Single fixed 8/8 | 2.95% | 30.37% | 27.9% | 1.21 | 27.6 |
| Barbell 20/80 fixed 8/8, immediate trail | 6.80% | 9.01% | 48.0% | 1.56 | 31.5 |
| Barbell 20/80 fixed 16/16, delay5 | 4.06% | 13.01% | 47.2% | 1.49 | 24.8 |
| Barbell 30/70 fixed 20/40, delay5 | 3.06% | 15.51% | 42.7% | 1.44 | 21.1 |
| Capped ATR 2R | 2.02% | 54.72% | 28.2% | 1.15 | 27.0 |

The 8/8 immediate barbell is the only viable execution family, but does not meet the 10% monthly target on historical data.

## Entry-mode ablation

| Mode | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|
| Mean reversion only | 1.10% | 9.59% | 44.1% | 1.30 | 8.9 |
| Breakout only | 6.54% | 9.80% | 47.8% | 1.56 | 30.4 |

The combined source mixes incompatible mean-reversion and breakout assumptions. The breakout component produces nearly all of the positive behavior.

## Breakout-only stress and pure holdout

| Set | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|
| 1x LiteFinance mock | 6.54% | 9.80% | 47.8% | 1.56 | 30.4 |
| 2x | 5.86% | 10.42% | 46.5% | 1.48 | 30.5 |
| 3x | 5.40% | 14.81% | 45.2% | 1.43 | 30.7 |
| Pure recent M15 holdout | 19.41% | 5.05% | 50.0% | 2.15 | 45.0 |

## Decision
`RESEARCH_COMPONENT — BREAKOUT_ONLY`

The breakout-only component has balanced frequency and reasonable cost resistance but fails the full-history 10% monthly goal at 0.75% risk. Its recent holdout is strong but short. The mean-reversion component is rejected. No risk scaling or parameter tuning is performed yet; first validate the locked breakout form across additional windows.
