# CHAMPION component ablation — corrected H1 mapping

## Method
- H1 macro, MSI and TIA proxies are released only after their H1 candle closes: H1 start time + one hour.
- M5 decisions use completed bar *t-1*; entries occur at bar *t* open.
- All modes share HT2, ADX>=18, CHOP<58, movement>=10, 3-bar cooldown and one position/leg.
- Generic causal paper exit is used. This is not a reproduction of the original indicator's visually simulated boxes.

## Result

| Mode | Signals | Trades | Return | Max DD | WR | PF |
|---|---:|---:|---:|---:|---:|---:|
| Base, no H1 feature | 3,088 | 576 | -11.15% | 20.09% | 32.3% | 0.94 |
| Corrected H1 MSI only | 354 | 338 | -15.52% | 17.99% | 31.4% | 0.84 |
| Corrected H1 macro only | 181 | 176 | -2.88% | 7.90% | 30.1% | 0.95 |
| Corrected H1 TIA only | 262 | 258 | -9.53% | 16.50% | 31.4% | 0.88 |
| All corrected H1 features | 118 | 115 | +3.17% | 3.82% | 35.7% | 1.09 |

## Decision
No component is promoted.

The all-feature conjunction is the only positive result but has only 115 trades, a low PF (1.09), and severe selection/filtering risk. It is a sparse research hypothesis, not evidence of an edge. Corrected MSI is materially harmful in this first test, consistent with the postmortem from the previous projects. Macro reduces drawdown but is still negative. TIA is negative.

The next legitimate experiment is a longer-data, holdout-first test of the all-feature hypothesis only, without further tuning. It must be compared with a matched-frequency random/naive baseline and actual broker-spread scenarios.
