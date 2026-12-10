# BIAS / VALIDATION AUDIT — 2026-08-11

Pre-Phase-3 audit of the canonical Triple SR V1.2.2 engine, data pipeline, and
the project engines/pipelines inherited from `uploads/`.

## 1. Causality / look-ahead

| Test | Result |
|---|---|
| Closed-bar j=i-1 decision, open-bar i entry (Triple, V8) | ✅ PASS — both builders compute quality/extension/halftrend at j=i-1 and signal at i. Entry uses `row.open` of bar i. |
| Causality mutation: perturb 2nd half of data | ✅ PASS — pre-split trades unchanged (P&L max diff = 0.0 after perturbation). |
| Determinism (run twice) | ✅ PASS — ledgers identical. |
| MT5 parity (timestamps/directions) | ✅ PASS — 156/156 signals, 142/142 entries+exits, P&L within $0.01. |
| Trail values applied from next bar (no retroactive fill) | ✅ PASS — trail ratchets after the stop_hit check; calculated stop only takes effect on bar i+1. |
| Rollover flat fires at bar open BEFORE intrabar H/L | ✅ PASS (fixed 2026-08-11) — execution_lab ordering now matches MQ5 V1.2.2: rollover check runs before stop_hit; on 20:55 UTC bar exit is at open + half-spread + slippage. |
| ATR-based stop distance (future work) | ⚠️ GUARDRAIL ADDED — entry uses fixed 16pt distance for Triple/V8 so this is latent; `execution_lab._distance` comment updated. Any future ATR-mode strategy must pass a shifted (t-1) ATR to avoid using current-bar TR at entry. |

The MSI same-hour higher-TF bug that destroyed 97% of fictional profit in earlier
versions is **not present** — Triple uses no higher-timeframe security call;
CHAMPION's MTF mode is explicitly excluded; `test_champion_components.py` uses
`pd.merge_asof(..., direction='backward')` with H1 data shifted by +1 hour.

## 2. Data integrity / operating-on-correct-data

| Data source | Used by core | Notes |
|---|---|---|
| `data/raw/GOLD m5.txt` (100k bars, 2025-01-22 → 2026-06-23) | ✅ historical baseline | Median spread 8pt (older demo feed); 368 gaps >3× cadence. |
| `data/raw/GOLD {m1,m15,m30,h1}.txt` | ⚠️ partial | M1 only has ~3 months (insufficient for regime research); M15/M30/H1 go back to 2021-2022 but **no Triple/V8 runner uses them** yet. |
| `data/raw/XAUUSD_o_*.csv` (Jun–Jul 2026, 22pt median spread) | ✅ recent baseline | Matches MT5 exports used for parity. |
| `uploads/QF_Preflight_PERIOD_M5_Rates.csv` (2026-06-01 → 2026-08-11, 14k bars) | ✅ Phase-2 reconciliation, now canonical real feed | 22pt median, p95=47, max=52. Only 8% of bars exceed the 35pt mock spread. |
| `uploads/QF_Preflight_Ticks.csv` (6h window, 76k ticks) | ✅ spread audit | Constant 22pt during capture. |
| `uploads/QF_Preflight_SymbolAudit.csv` | ✅ calibration confirmed | Field-for-field match with saved LiteFinance calibration. |
| `uploads/QF_Triple_SR_V1_2_*Backfill.csv` | ✅ signal/ledger parity vs MT5 | 142/142 entries match on demo-recent export. |
| `uploads/{GOLD,XAUUSD}_*.{txt,csv}` (duplicates of data/raw) | ignored | Duplicate of data/raw; not double-counted. |
| Older sweep engines (`unified_sweep_engine.txt`, `m5_deep_sweep.txt`, `memory_safe_tuner.txt`, `quick_sweep.txt`, etc.) | ❌ not executable | Hard-coded `/home/user/project/...` paths; pre-quantforge Projects 1–3 code that contained the MSI look-ahead bug. Retained as historical artifacts; not imported. |
| BDIE / EROE / parity_core / balance_core / order_core | ❌ superseded | Their functions (bias checks, execution/risk/order modeling, parity layers) are rebuilt in `core/` as smaller audited modules. |

**Data window weakness (flagged per BIAS A5/E4):** The primary traded-TF corpus (M5) is only ~17 months old (2025-01 → 2026-08). H1/M15/M30 go back to 2021-22 but Triple V1.2.2 has not been rebuilt/backtested on them (Triple is M5-only, chart-TF TIA). This means we have NOT seen:
- 2022-2024 secular bear/cycle in gold;
- prolonged multi-month sideways/chop regimes;
- rate-shock/news-spike regimes outside this window.

Acceptance holdout results must be treated with this regime-limitation caveat.

## 3. Overfitting / sweep-tuning bias

### 3a. Frozen parameters are NOT from a wide in-sample sweep over this corpus.

Triple V1.2.2 parameters (SL16, activation+16, lock+1, trail 5-bar delay / 3-pt trigger / 4-pt step, 72-bar cap, rollover-flat 20:55) come from iterative parity-matching and execution-model development, not from a grid sweep optimizing PF/WR on the M5 data. That is the correct provenance for a frozen candidate.

### 3b. Parameter sensitivity (perturbation around SL=16, historical M5)

| SL | Trades | WR | PF | Return | DD |
|---:|---:|---:|---:|---:|---:|
| 12 | 1083 | 43.6% | 1.50 | 479% | 12.6% |
| 14 | 1053 | 47.8% | 1.52 | 438% | 9.8% |
| 15 | 1039 | 49.4% | 1.51 | 408% | 10.0% |
| **16** | **1025** | **50.8%** | **1.51** | **389%** | **8.9%** |
| 17 | 1003 | 53.0% | 1.57 | 405% | 8.8% |
| 18 |  983 | 54.7% | 1.61 | 403% | 7.2% |
| 20 |  954 | 55.9% | 1.54 | 325% | 9.1% |

Observation: wider stops (17-20) improve WR to 53-56% and PF to 1.54-1.61 with similar or better DD. **This is an overfitting-relevant finding but does NOT authorize changing SL** — the frozen SL16 is the value with which MT5 parity was certified; any change must go through the hypothesis queue (PROPOSED → PREDECLARED → OFFLINE_TESTED → HOLDOUT_TESTED → PARITY_TESTED).

### 3c. Cost-stress resilience (full preflight, real median base)

| Multiplier | WR | PF | Return | DD |
|---:|---:|---:|---:|---:|
| 1x (22pt / 3pt slip / $10 RT) | 48.4% | 1.36 | 51.5% | 11.9% |
| 2x | 47.8% | 1.34 | 48.7% | 12.2% |
| 3x | 46.8% | 1.24 | 36.5% | 16.6% |
| 5x | 46.2% | 1.17 | 25.5% | 17.6% |

Interpretation: strategy remains profitable at 2×/3× friction (crisis spreads), but PF drops to 1.17 at 5× — below the 1.20 quality floor. This is acceptable for a first candidate but argues for spread-regime filtering (skip entries when spread >2× median) — a Phase-4 hypothesis.

## 4. In-sample vs holdout (cut = 2026-07-22 UTC)

| Metric | In-sample (Jun 1 – Jul 21) | Holdout (Jul 22 – Aug 11, ~20 days) | Retention |
|---|---:|---:|---:|
| Trades | 143 | 38 | — |
| Win rate | 49.7% | 44.7% | 0.90 |
| Profit factor | 1.42 | 1.16 | 0.82 |
| Monthly net | 27.4% | 7.4% | **0.27** |
| Max DD | 11.9% | 6.5% | better |
| TPM | 85.6 | 56.6 | 0.66 |

Holdout PF (1.16) is below the 1.20 floor; WR (44.7%) below the 45% floor; monthly net (7.4%) below 10%. DD is better in holdout, which suggests the edge is real but weaker on recent data — this is not catastrophic decay but confirms the strategy needs either chop/regime filtering (Phase 4) or exit tuning (Phase 3) before demo promotion. **Verdict: RESEARCH_ONLY (3/12 acceptance gates).**

## 5. Known residual risks (do not bypass)

1. **Data window is short.** M5 only covers ~17 months. Any walk-forward must use small windows and short OOS folds to avoid luck.
2. **Spread is modeled as static per-run.** A future improvement is per-bar spread from the CSV (the preflight data has it); currently entry cost uses a scalar and exit costs use scalar slippage. A stress with per-bar spread is a Phase-3/4 hypothesis.
3. **No slippage distribution.** We model fixed $0.03 adverse slippage; real ticks during news can gap. The 3×/5× cost stress partially covers this, but a tick-level slip model is future work.
4. **V8 is archived and must not be re-introduced without rebuild.** V8's clock-blackout/quality logic is independent; do not stack V8 and Triple.
5. **Sweep engines in `uploads/` must not be executed.** They import from hard-coded absolute paths and are from the pre-correction era (MSI lookahead, fabricated metrics). Treat as historical reading only.
6. **Demo Executor EA does not exist yet.** When built, default `AllowDemoOrders=false`.

## 6. Bias checklist (aligned with BIAS_BUG_FRAUD_OVERFIT_DETECTION_SYSTEM v2.0)

- A1 Data completeness: ✅ (14k valid bars, 51 gaps in preflight; all documented)
- A2 Price continuity: ✅ (no stuck prices, OHLC valid)
- A3 Timezone: ✅ (server UTC+3 normalized to UTC; rollover at 20:55 UTC)
- A4 Split/dividend: ✅ N/A (Gold CFD)
- A5 Data window bias: ⚠️ 17 months M5; flag regimes limited
- A6 Broker vs generic: ✅ (real preflight compared; drift quantified)
- B1 Same-bar look-ahead: ✅ (j=i-1, entry at open i)
- B2 Cross-TF look-ahead: ✅ (no cross-TF in Triple; CHAMPION merge_asof backward)
- B3 Repainting: ✅ (deterministic; HT/EMA causal)
- B4/B5 Universe/calendar: ✅ N/A
- C1 Entry realism: ✅ (open + half-spread + slippage)
- C2 Stop-first ties: ✅
- C3 Crisis spread: ✅ (2x/3x/5x stress run)
- C4 Commission: ✅ ($10 RT/lot = $0.10/trade at 0.01)
- C5 Variable slippage: ⚠️ not modeled; covered by stress multipliers
- C6 Margin: ✅ (RiskGovernor; future live needs broker margin constant)
- D1 DSR: not yet computed (future)
- D2 OOS validation: ⚠️ holdout PF 1.16 (below floor)
- D3 Walk-forward: not yet computed (queued Phase 3/4)
- D4 Monte Carlo: exists in core/validation.py (not yet run on preflight)
- D5 Parameter sensitivity: ⚠️ SL 18 beats SL 16 WR/PF → hypothesis queue
- D6 Non-normal returns: acknowledged (future)
- E1 Bull/bear decomposition: future regime split
- E2 Drift independence: future random-entry baseline
- E3 Sideways/chop: not yet quantified (Phase 4)
- E4 Min data length: ⚠️ 17 months M5; HTF data available but not consumed
- F1 End-to-end reconciliation: ✅ (142/142 Python↔MT5)
- F2 Filters active: ✅ (HT2/HT4/TIA/movement gates fire; verified)

## 7. Actions

1. Proceed to Phase 3 (exit-matrix sweep) on frozen entries, holdout-only scoring.
2. Log SL=17/18 improvement as a quarantined hypothesis (NOT a change to V1.2.2).
3. Add walk-forward windows and Deflated Sharpe to validation.
4. When real-preflight extends past 4+ additional months, refresh holdout.
5. Do NOT import or execute any `*.txt` sweep/engine files from `uploads/` directly — they are pre-correction artifacts.
