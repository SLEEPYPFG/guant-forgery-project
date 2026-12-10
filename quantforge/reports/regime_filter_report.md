# Phase 4 — regime/chop filter ablation

Holdout cutoff 2026-07-22 (UTC). IS=10,098 OOS=3,959 hist=100,022 bars. Elapsed 18.6s, evals cached=60.

## Baselines (no filter)

| Profile | Window | Trades | WR | PF | Mo% | DD% | TPM |
|---|---|---:|---:|---:|---:|---:|---:|
| V1_2_2_baseline | IS | 143 | 49.7% | 1.42 | 27.3% | 11.9% | 85 |
| V1_2_2_baseline | OOS | 41 | 43.9% | 1.18 | 8.6% | 6.5% | 61 |
| HX002_high_WR | IS | 150 | 50.0% | 1.52 | 37.0% | 16.0% | 90 |
| HX002_high_WR | OOS | 43 | 51.2% | 1.48 | 24.4% | 4.7% | 64 |
| HX001_high_PF | IS | 150 | 47.3% | 1.45 | 33.7% | 17.6% | 90 |
| HX001_high_PF | OOS | 42 | 47.6% | 1.81 | 41.7% | 4.9% | 63 |

## Top single-feature filters (IS, HX002_high_WR base)

| Feature | Op | Threshold | WR | PF | Mo% | DD% | TPM | Pass% |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| er14 | >= | 0.3 | 57.0% | 2.04 | 33.8% | 12.5% | 47 | 55% |
| er14 | >= | 0.2 | 55.5% | 1.94 | 43.4% | 12.4% | 66 | 75% |
| er14 | >= | 0.25 | 55.3% | 2.02 | 40.4% | 12.0% | 56 | 64% |
| er14 | >= | 0.15 | 54.5% | 1.80 | 41.3% | 13.7% | 72 | 82% |
| chop14 | <= | 45 | 52.6% | 1.84 | 35.1% | 10.1% | 57 | 64% |
| er14 | >= | 0.1 | 52.3% | 1.63 | 36.3% | 14.0% | 78 | 87% |
| bar_range_atr | >= | 0.9 | 51.5% | 1.63 | 28.5% | 11.4% | 58 | 63% |
| chop14 | <= | 50 | 51.2% | 1.68 | 40.2% | 12.5% | 77 | 86% |
| bar_range_atr | >= | 0.5 | 50.3% | 1.55 | 38.0% | 16.0% | 89 | 99% |
| session_asia | <= | 0 | 50.0% | 1.67 | 33.2% | 14.3% | 63 | 71% |
| chop14 | <= | 55 | 50.0% | 1.61 | 40.1% | 14.6% | 84 | 94% |
| rollover_hour | <= | 0 | 50.0% | 1.58 | 38.6% | 14.7% | 85 | 95% |
| chop14 | <= | 65 | 50.0% | 1.52 | 37.0% | 16.0% | 90 | 100% |
| spread_atr | <= | 0.25 | 50.0% | 1.52 | 37.0% | 16.0% | 90 | 100% |
| spread_atr | <= | 0.35 | 50.0% | 1.52 | 37.0% | 16.0% | 90 | 100% |

## Forward-selected ensemble

Rules (in order added): [('er14', '>=', 0.3)]

| Step | Added | WR | PF | Mo% | DD% | TPM |
|---|---|---:|---:|---:|---:|---:|
| 1 | ('er14', '>=', 0.3) | 57.0% | 2.04 | 33.8% | 12.5% | 47 |

## Final holdout / historical cross-validation (one-shot)

| Ensemble | Exit profile | IS WR | IS PF | IS Mo% | **OOS WR** | **OOS PF** | OOS Mo% | OOS DD | OOS TPM | Hist WR | Hist PF |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_filter | V1_2_2_baseline | 49.7% | 1.42 | 27.3% | **43.9%** | **1.18** | 8.6% | 6.5% | 61 | 50.8% | 1.51 |
| no_filter | HX002_high_WR | 50.0% | 1.52 | 37.0% | **51.2%** | **1.48** | 24.4% | 4.7% | 64 | 50.2% | 1.49 |
| no_filter | HX001_high_PF | 47.3% | 1.45 | 33.7% | **47.6%** | **1.81** | 41.7% | 4.9% | 63 | 46.3% | 1.48 |
| best_single | V1_2_2_baseline | 53.2% | 1.65 | 22.0% | **47.1%** | **1.27** | 5.4% | 3.5% | 25 | 56.1% | 1.86 |
| best_single | HX002_high_WR | 57.0% | 2.04 | 33.8% | **44.4%** | **1.30** | 7.1% | 4.7% | 27 | 56.9% | 1.92 |
| best_single | HX001_high_PF | 54.4% | 1.83 | 28.7% | **44.4%** | **1.90** | 21.7% | 4.4% | 27 | 52.8% | 1.89 |
| forward_selected | V1_2_2_baseline | 53.2% | 1.65 | 22.0% | **47.1%** | **1.27** | 5.4% | 3.5% | 25 | 56.1% | 1.86 |
| forward_selected | HX002_high_WR | 57.0% | 2.04 | 33.8% | **44.4%** | **1.30** | 7.1% | 4.7% | 27 | 56.9% | 1.92 |
| forward_selected | HX001_high_PF | 54.4% | 1.83 | 28.7% | **44.4%** | **1.90** | 21.7% | 4.4% | 27 | 52.8% | 1.89 |

## Discipline

Holdout was examined ONCE after model selection on IS. If no candidate achieves OOS WR>=55% with PF>=1.4, that result is reported honestly — no further iteration on holdout.
