# V8 quality-first scan — entry score and exit-delay attribution

## Entry quality matrix

| Quality threshold | Exit model | Signals | Trades | Monthly net | DD | WR | PF | TPM |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| >=0 | fixed 16/16 | 3,328 | 1,868 | -0.62% | 21.22% | 33.3% | 0.97 | 108.6 |
| >=0 | protective runner, delay 3 | 3,328 | 2,245 | +10.86% | 6.31% | 40.4% | 1.46 | 130.5 |
| >=2 | protective runner, delay 3 | 3,328 | 2,245 | +10.86% | 6.31% | 40.4% | 1.46 | 130.5 |
| >=3 | protective runner, delay 3 | 3,328 | 2,245 | +10.86% | 6.31% | 40.4% | 1.46 | 130.5 |
| >=4 | fixed 16/16 | 2,896 | 1,633 | -0.73% | 25.93% | 34.4% | 0.96 | 94.9 |
| >=4 | protective runner, delay 3 | 2,896 | 2,006 | +10.07% | 5.11% | 41.4% | 1.46 | 116.6 |

The current score is too permissive at thresholds 2–3: every V8 signal already passes. Threshold 4 reduces trades by 13%, improves DD and WR slightly, but not enough to meet balanced acceptance frequency or win-rate targets.

## Exit-delay scan using quality >=4

| Runner delay | Monthly net | DD | WR | PF | TPM |
|---:|---:|---:|---:|---:|---:|
| 0 bars | 8.88% | 5.02% | 41.4% | 1.40 | 116.7 |
| 3 bars | 10.07% | 5.11% | 41.4% | 1.46 | 116.6 |
| 5 bars | **11.06%** | **4.62%** | **41.6%** | **1.51** | 116.3 |
| 7 bars | 10.60% | 6.05% | 41.4% | 1.49 | 115.2 |

## Decision
The delayed runner improves exit efficiency: 5 bars is the strongest tested delay in this narrow scan. But this profile is not promotable because it has 41.6% WR, 116 TPM and no completed independent holdout/walk-forward test.

The next entry-quality iteration should target signal **state**, not another generic filter: trend age, entry extension from HalfTrend, MFE/MAE after signal, and corrected H1 agreement must be separately tested without changing exits.
