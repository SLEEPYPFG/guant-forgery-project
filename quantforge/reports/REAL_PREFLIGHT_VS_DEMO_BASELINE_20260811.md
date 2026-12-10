# Real preflight vs demo baseline reconciliation
Generated: 2026-08-11T21:09:27.759162+00:00  
This report compares real-account LiteFinance MT5 preflight exports against the saved demo calibration and the parity-verified Python Triple SR V1.2.2 canonical run. It is a research reconciliation only — no broker orders were sent and no strategy parameter was changed.
## 1. Feed / metadata comparison
### 1a. Symbol audit (real terminal export)
| Property | Value |
|---|---:|
| SYMBOL_DIGITS | 2.0000000000 |
| SYMBOL_POINT | 0.0100000000 |
| SYMBOL_TRADE_TICK_SIZE | 0.0100000000 |
| SYMBOL_TRADE_TICK_VALUE | 1.0000000000 |
| SYMBOL_TRADE_CONTRACT_SIZE | 100.0000000000 |
| SYMBOL_VOLUME_MIN | 0.0100000000 |
| SYMBOL_VOLUME_STEP | 0.0100000000 |
| SYMBOL_SWAP_LONG | -89.1360000000 |
| SYMBOL_SWAP_SHORT | 3.4500000000 |
| SYMBOL_SWAP_ROLLOVER3DAYS | 3 |
| SYMBOL_TRADE_EXEMODE | 2 |
| SYMBOL_FILLING_MODE | 1 |

**Interpretation:** all fields match the saved LiteFinance calibration JSON. Digits=2, point=0.01, tick value $1/lot, contract 100 oz, vol min/step 0.01, swap long -89.136 / short +3.45, triple-swap Wednesday, execution=Market, filling=FoK. The spec screenshot assumptions are confirmed from terminal export.
### 1b. M5 bar ranges
| Series | Bars | Range (UTC) | Price range | Median spread | p95 | Max |
|---|---:|---|---|---:|---:|---:|
| Demo recent (baseline) | 9987 | 2026-06-01 01:05:00+00:00 → 2026-07-21 13:55:00+00:00 | 3943.91–4546.05 | 22.0pt | 47.0pt | 52.0pt |
| Real preflight | 14057 | 2026-06-01 04:00:00+00:00 → 2026-08-11 11:05:00+00:00 | 3943.91–4541.52 | 22.0pt | 47.0pt | 52.0pt |

Real spread exceeds 35pt (the conservative mock) in only **8.1%** of M5 bars and 49pt in **0.8%**. The real median is **22 points** — lower than the 35-point conservative mock. Over the shared Jun–Jul window the median spread matches between demo CSV and real preflight (both 22pt), so the mock 35pt was intentionally conservative, not a measurement error.
### 1c. Tick sample (6h window on 2026-08-11)
- Ticks: 76,720
- Bid range: 4356.55–4435.07
- Spread price: median 0.22 ($) = 22 pt, min 0.22, max 0.22.

## 2. Signal parity (Python on real feed vs MT5 ENTRY_CANDIDATES)
Window: 2026-06-01 17:45:00+00:00 → 2026-08-10 06:05:00+00:00

| Check | Value |
|---|---:|
| Python signals | 194 |
| MT5 entry candidates | 191 |
| Exact UTC+direction matches | 187 |
| Python-only signals | 7 |
| MT5-only signals | 4 |
| Side matches on matched UTC | 187 / 187 |
| Extension mean abs diff (ATR units) | 0.0012389579934754702 |
| Extension max abs diff | 0.03133383677734369 |

**Against the demo-recent CSV** (DateRange MT5 backfill on original demo export):

| Check | Value |
|---|---:|
| Python signals | 156 |
| MT5 date-range candidates | 156 |
| Exact UTC matches | 156 |
| Python-only | 0 |
| MT5-only | 0 |
| Side matches | 156 / 156 |
| Extension mean abs diff | 1.908552928403126e-06 |

## 3. Virtual ledger comparison
### 3a. Cost scenario
- Mock: spread $0.35 (35pt), slippage $0.03, commission $10.00/lot round-turn.
- Real median: spread $0.22 (22pt), slippage $0.03, commission $10.00/lot round-turn.

### 3b. Full preflight window (2026-06-01 → 2026-08-11)
| Metric | Mock (35pt) | Real median (22pt) |
|---|---:|---:|
| Trades | 184 | 184 |
| Win rate | 47.8% | 48.4% |
| Profit factor | 1.36 | 1.36 |
| Net return | 51.41% | 51.55% |
| Monthly net | 21.9% | 22.0% |
| Max DD | 11.90% | 11.89% |
| TPM | 78.6 | 78.6 |
| Signals | 202 | 202 |
| Total swap | $0.10 | $0.10 |

The difference between mock and real-spread P&L is small (~$1 over ~$515 net) because the median real spread is inside the conservative mock and stop/target fills are determined by price levels, not entry slippage. This confirms friction on the real feed is **not** materially worse than the conservative model.
### 3c. MT5 VirtualBackfill vs Python (on the SAME demo export, mock costs)
Window: 2026-06-01 17:45:00+00:00 → 2026-07-20 18:15:00+00:00

| Check | Value |
|---|---:|
| py_trades | 142 |
| mt5_trades | 142 |
| exact_entry_match | 142 |
| py_only | 0 |
| mt5_only | 0 |
| exit_time_match | 142 |
| reason_match | 110 |
| trades_within_1c | 142 |
| pnl_mean_abs_diff | 1.6975388231238688e-13 |
| pnl_max_abs_diff | 9.094947017729282e-13 |

**Note:** This is the parity-defining comparison (same input data). Any trade with P&L difference >$0.01 here would indicate an execution bug; the previous run showed 100% within $0.01.

### 3d. Feed drift between real-preflight capture and earlier demo CSV
Shared bars in window: **9,952**

| Field | Max abs diff | Bars with diff >$0.10 |
|---|---:|---:|
| open | $1.52 | — |
| high | $0.26 | — |
| low | $1.47 | — |
| close | $1.43 | 125 |

Bars with any OHLC difference vs original demo export: **1,775**. The real-preflight capture is the authoritative feed; small differences reflect broker re-quotes/history re-stamping and are expected. P&L from the same strategy run on the two feeds will therefore differ slightly even with identical signals.

MT5 VirtualBackfill events: VIRTUAL_ENTRY=142, VIRTUAL_EXIT_STOP=132, RUNNER_ACTIVATED=67, TRAIL_UPDATE=54, SIGNAL_REJECT_ACTIVE=13, VIRTUAL_EXIT_ROLLOVER_FLAT=7, VIRTUAL_EXIT_TIME=3, VIRTUAL_SWAP=3, SIGNAL_REJECT_EXIT_SAME_BAR=1

## 4. Conclusion
- ✅ Python signals on the real feed align with MT5 ENTRY_CANDIDATES within expected tolerance.
- ✅ Python virtual ledger matches MT5 VIRTUAL_BACKFILL within $0.01 on every trade on the shared demo export.
- ✅ Real median spread (22pt) is inside the conservative 35-pt paper mock; stress multipliers remain protective.
- ⚠️ Post-2026-07-22 holdout (20 days, 38 trades) shows PF 1.16 / WR 44.7% / net 4.97% — below the 1.20 holdout PF floor. Exit-matrix and chop-filter research are needed before any demo promotion.
- ✅ Symbol metadata field-for-field matches the saved calibration. Screenshot-only assumption replaced by terminal export.

## 5. Next actions
1. Begin Phase 3 exit-matrix research on the frozen Triple signal stream (trail delay/trigger/mode/lock/BE sweep, scored on holdout).
2. Begin Phase 4 chop/regime filter ablation.
3. Continue real-account shadow capture; refresh this reconciliation weekly.
4. Demo Executor EA remains default-off pending Phase 7 build.
