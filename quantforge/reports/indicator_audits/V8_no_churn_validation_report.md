# V8 no-churn candidate — Step 3–5 validation update

## Exit/reversal matrix

| Profile | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|
| 72-bar time, ignore opposite signal | **12.58%** | **8.38%** | **50.3%** | **1.58** | 64.7 |
| 24-bar time, ignore opposite | 7.29% | 23.14% | 48.9% | 1.40 | 72.0 |
| 48-bar time, ignore opposite | 11.19% | 6.54% | 50.7% | 1.55 | 66.9 |
| 72-bar time, exit on opposite | 11.47% | 9.69% | 47.3% | 1.57 | 67.7 |
| 72-bar time, queued reverse | 11.07% | 14.35% | 46.0% | 1.46 | 80.5 |

The no-churn policy is preferred: do not prematurely exit a runner simply because an opposite signal appears. The 72-bar time cap is the current best tested cap.

## LiteFinance-style stress

| Cost | Monthly net | DD | WR | PF | TPM |
|---:|---:|---:|---:|---:|---:|
| 1x mock | 12.58% | 8.38% | 50.3% | 1.58 | 64.7 |
| 2x mock | 11.84% | 8.40% | 49.5% | 1.53 | 64.7 |
| 3x mock | 11.40% | 8.09% | 49.2% | 1.51 | 64.4 |

## Pure non-overlap holdout
2026-06-23 to 2026-07-21: 74 closed trades, 14.41% monthly annualized-equivalent period rate, 4.08% DD, 48.6% WR, PF 1.49, 79.3 TPM. It is positive but too short and slightly over the normal 75 TPM cap.

## Monthly stability screen
14 of 18 monthly windows met a preliminary positive-quality condition: >=5% net monthly, PF>=1.2, DD<=15%. This is a monthly stability screen, not a proper anchored walk-forward optimization test. February and July 2025 were losing/weak, and several windows have limited trade counts.

## Current status
`STRONG_RESEARCH_CANDIDATE — PENDING_PROPER_WALK_FORWARD_AND_PARITY`

It meets the balanced intraday profile on the historical aggregate at normal costs: WR 50.3%, PF 1.58, DD 8.38%, 64.7 TPM and 12.58% monthly net. It is not paper-demo eligible until exact signal parity, properly formed walk-forward, account lot feasibility and broker demo confirmation are completed.
