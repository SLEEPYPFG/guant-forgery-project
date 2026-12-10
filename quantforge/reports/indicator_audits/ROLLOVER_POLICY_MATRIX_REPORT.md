# XAUUSD_o rollover policy matrix — broker-calibrated account form

## Test scope

This test uses the terminal-verified `XAUUSD_o` point/tick, $5/lot-per-deal commission and point-mode swap schedule on the actual `.01` single-runner account form. It is not a retune of signal logic.

The only execution-policy difference is:

- **Accrue swap:** existing 72-bar time cap; open positions carry through LiteFinance server midnight when necessary.
- **Flat before rollover:** force an open position flat at **20:55 UTC**, five minutes before the observed 21:00 UTC server-midnight financing boundary, and suppress an entry eligible exactly at 20:55.

Server schedule: UTC+3; Wednesday triple swap. The engine accrues financing causally at rollover. Source data gaps can leave a small residual rollover count in a historical OHLC replay; a real EA timer/new-bar guard can close precisely at 20:55 when the market is open.

## Account-form full-history result

| Candidate | Policy | Monthly net | DD | PF | TPM | Modeled swap | Flat exits |
|---|---|---:|---:|---:|---:|---:|---:|
| V8 quality single runner | Accrue swap | 32.51% | 13.02% | 1.68 | 65.6 | -$151.06 | 0 |
| V8 quality single runner | Flat 20:55 UTC | 32.24% | **11.59%** | **1.73** | 66.0 | -$9.60 | 170 |
| Triple extension single runner | Accrue swap | 38.11% | 8.24% | 1.97 | 52.6 | -$58.64 | 0 |
| Triple extension single runner | Flat 20:55 UTC | 36.70% | **6.26%** | **1.97** | 52.8 | -$5.79 | 90 |

These historical monthly values use the forced actual minimum-lot 1.6%-initial-stop account form. They are research statistics, not expected returns.

## Separate supplied recent-source holdout

| Candidate | Policy | Monthly-period net | DD | PF | TPM | Modeled swap |
|---|---|---:|---:|---:|---:|---:|
| V8 quality single runner | Accrue swap | 37.83% | 18.90% | 1.56 | 83.1 | -$18.24 |
| V8 quality single runner | Flat 20:55 UTC | **39.39%** | **12.30%** | **1.64** | 83.1 | -$3.46 |
| Triple extension single runner | Accrue swap | 49.76% | 9.00% | 1.96 | 72.3 | -$8.26 |
| Triple extension single runner | Flat 20:55 UTC | 45.71% | **7.37%** | **1.96** | 72.9 | +$0.17 |

## Decision

The broker-specific financing policy has earned a place as a **proposed V1.2 execution change for both candidates**:

- It materially reduces negative rollover exposure.
- It improves or preserves PF and materially reduces drawdown.
- For Triple it trades some historical return for lower drawdown and much lower financing uncertainty; this is consistent with the user’s balanced-risk objective.
- V8 remains outside the balanced holdout TPM band even after this improvement.

The current V1.1 Pine scripts remain preserved. Rollover flattening will be implemented as a separately versioned V1.2 paper/demo form, not silently inserted into V1.1.

## Remaining proof

The four-week demo must record actual swap debit/credit and the timing of each forced rollover closure. The broker terminal values are now calibrated; live/demo fill evidence remains outstanding.
