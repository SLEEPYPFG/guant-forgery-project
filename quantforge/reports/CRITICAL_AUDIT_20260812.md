# Critical Deep-Scan Audit — 2026-08-12

## Scope
Word-for-word rescan of all 333 files under `quantforge/` and 338 files under `uploads/`, with line-by-line verification of:
- core engine, data loader, canonical runs, execution lab, indicators
- all MT5 adapters (V1.2, V1.2.1, V1.2.2, V1.3)
- Phase 3 exit-matrix and Phase 4 regime-filter research code
- dashboard/app.py wiring, preflight pipeline, reconciliation tools
- safety gating (demo gate, acceptance profiles, smart journal)
- bias/lookahead/sweep-overfit/forward-leak at every decision point

V1.2.2 golden ledger was re-verified bit-for-bit before and after every change.

---

## CRITICAL BUG FOUND: ER Filter 1-Bar Lookahead (FIXED)

### Location
- `core/canonical_runs.py::_apply_er_filter` (the gate for V1.3.0-RC1)
- `research/indicators/regime_filter_ablation.py::apply_filter_mask` (used by Phase 4 ablation scripts)
- Propagated into `research/indicators/regime_filter_refined.py` via import

### What the bug was
`triple_v1_2.build` sets `exec_signal=1` at **row i** (the entry bar's open), having made the decision on closed bar **j = i−1**. The ER filter was written as:

```python
mask = out["er14"] < threshold      # ← reads er14[i] (entry bar)
out.loc[mask, "exec_signal"] = 0
```

`er14[i]` is computed by `efficiency_ratio(close, 14)[i]` = `|close[i] − close[i−14]| / Σ|close[k]−close[k−1]| for k=i−13..i`. That sum **includes close[i]**, which is the close of the entry bar i — information that does not yet exist at the moment of entry (entry is at the **open** of bar i). MQ5 correctly computes ER at the decision bar `b = i−1` (see `QF_Triple_SR_V1_3_VirtualBackfill.mq5:64` where `er=ER(r,b,InpErLength)` with `b=i-1`).

### Effect on V1.3-RC1 numbers (pre-fix → post-fix, full preflight, real spread)

| Metric | Buggy (claimed) | Corrected (causal) |
|---|---|---|
| Trades | 137 | 138 |
| Win rate | **55.5%** | **51.4%** |
| Profit factor | **1.91** | **1.66** |
| Net return | 88.1% | 70.2% |
| Monthly | 37.6% | 30.0% |
| Max DD | 12.4% | **16.2%** (fails <15% gate) |
| TPM | 58 | 59 |
| Exit reasons (stop/stop_tie/time/roll) | 95/37/3/2 | 97/35/4/2 |

### Holdout (Jul 22 – Aug 11, warmup 10d)
| Metric | Buggy | Corrected |
|---|---|---|
| Trades | 27 | 42 |
| WR | 55.6% | 54.8% |
| PF | 1.80 | 1.61 |
| Monthly | 23.1% | 18.6% |
| DD | 4.4% | 5.0% |
| TPM | 40 | 43 |

### HX-005 (conservative V1.2.2 exits + ER≥0.20, corrected)
- Full: 135 trades, WR 47.4%, PF 1.32, mo 15.0%, DD 13.0% — **fails PF≥1.4 and WR≥55%**
- Holdout: 41 trades, WR 51.2%, PF 1.28, mo 9.1% — **fails all gates**

### Historical walk-forward (corrected, 4 folds Sep25–Jun23)
| Fold | IS WR/PF/TPM | OOS WR/PF/mo/DD/TPM |
|---|---|---|
| Sep→Nov → Nov→Dec | 46.7%/1.29/39 | 44.1%/**0.95**/−3.5%/**20.6%**/82 |
| Nov→Jan → Jan→Feb | 48.5%/1.47/65 | 41.8%/1.09/+6.3%/**28.0%**/75 |
| Jan→Mar → Mar→Apr15 | 44.8%/1.17/82 | 53.7%/1.57/+43.2%/17.0%/104 |
| Mar→May → May→Jun23 | 53.6%/1.66/99 | 52.4%/1.45/+24.6%/13.5%/71 |

Two folds are net-negative or flat (PF<1, DD>20%). The previously-reported "WF mean WR 54.5% PF 1.77" was inflated by the same lookahead and is **invalid**.

### Fix applied
- `core/canonical_runs.py::_apply_er_filter` now uses `er14.shift(1)` (decision-bar value) with a detailed causality comment.
- `research/indicators/regime_filter_ablation.py::apply_filter_mask` shifted all features by 1 bar when masking.
- Buggy regime cache renamed to `regime_filter_cache_BUGGY_LOOKAHEAD_20260812.json` (preserved for diffing).

### Status of V1.3.0-RC1 (HX-004)
- **Downgraded from PROPOSED to INVALID (lookahead).** Does not meet ≥55% WR or <15% DD gates on the full preflight once corrected, and WF shows unstable folds.
- The MQ5 files were ALWAYS causally correct (ER computed at decision bar); the Python side was the one leaking. **Do not send the current V1.3 RC1 MQ5 files for parity test yet** — they use ER≥0.20 which is based on buggy optimization; threshold must be re-tuned against corrected numbers first.

---

## OTHER FINDINGS / FIXES APPLIED

### Fixes applied this audit
1. **ER lookahead** (above) — fixed in canonical_runs.py and regime_filter_ablation.py.
2. **app.py dataset path**: `/api/run?dataset=preflight` was pointing at `uploads/QF_Preflight_PERIOD_M5_Rates.csv`; corrected to canonical `data/preflight/QF_Preflight_PERIOD_M5_Rates.csv`. JS-side label string also corrected for consistency.
3. **Workspace hygiene**: removed stale `core/execution_lab.py.bak` (13 KB backup of pre-fast-path version) and cleared `core/__pycache__` (96 KB).
4. **Dashboard restarted** (pid 2315, port 8000) to pick up fixes.

### Verified correct / unchanged
- **V1.2.2 golden parity** (GOLD m5.txt historical): 1023 trades, WR 50.83%, PF 1.5117, PnL $3872.41, swap −$2.88, reasons {stop:665, stop_tie:264, rollover_flat:53, time:41} — **0 drift before and after** every fix in this audit.
- **V1.2.2 real-preflight** (14,057 bars): 184 trades, WR 48.4%, PF 1.36, mo 22.0%, DD 11.9%, TPM 79 — unchanged.
- **Swap/triple-Wednesday convention**: MQL5 `day_of_week==3` (Wed where Sun=0) matches Python `weekday()==2` (Wed where Mon=0); golden swap total −$2.88 confirms.
- **Rollover-flat ordering**: fires at bar open of 20:55 UTC before evaluating stops (MQ5-matched); _apply_rollover_signal_block prevents same-bar re-entry.
- **Data parity**: data/preflight/ CSV is byte-correct vs uploads/ (14,057 rows, ISO vs `YYYY.MM.DD HH:MM` formats both parsed correctly via the ISO fallback in load_preflight_m5).
- **Opposite-signal handling**: Triple uses reverse_mode='ignore', so same-bar reversals can't occur; pending/reverse mechanism only fires for reverse_mode='exit_only'/'reverse'.
- **ATR in stop distance** for Triple: stop_mode='fixed' → _distance returns constant; no leak from current-bar ATR.
- **Demo executor**: safely in `adapters/mt5/_deprecated/`, AllowDemoOrders=false default, guards intact. It does NOT load in any import path.
- **V8**: archived, not stacked, not called by any default run; its signal code has no ER filter (no lookahead from this bug class).
- **Efficiency Ratio formula itself** (net/sum, close-to-close): matches MQ5 ER() exactly when aligned correctly; verified numerically.
- **Data-loader timestamp convention** (server wall-clock labelled UTC; builder subtracts 3h): preserved across load_ohlc and load_preflight_m5; golden parity proves it.

### Minor/non-blocking issues (no fix yet)
1. **`core/preflight_pipeline.py` writes ISO timestamps** to the canonical CSV (2026-06-01 04:00:00+00:00) while MQ5 exports use `YYYY.MM.DD HH:MM`. load_preflight_m5 has an ISO fallback that handles both, so parity is fine. Mixing is cosmetic.
2. **`reports/experiment_*.json`** are 2 small stale experiment stubs (4 KB total) from core/registry.py — harmless.
3. **`research/indicators/run_exit_matrix.py`** is the old brute-force 21k-grid script (13 KB) — present but never invoked; superseded by exit_matrix_fast.py.
4. **`uploads/*.txt` sweep engines** (unified_sweep_engine, memory_safe_tuner, m5_deep_sweep, quick_sweep, etc.): reference-only, have hard-coded `/home/user/project/05_engines_pipelines/...` paths and an MSI same-hour lookahead bug documented in prior audits. Not imported anywhere in quantforge/; confirmed by scanning all Python imports.
5. **V1.3 VirtualExecutionMonitor** has no `InpSpreadPrice` input; entries use real tick.ask/bid (correct for live), rollover exits use tick.bid/ask. Backfill uses fixed InpSpreadPrice=0.22. This is intentional: live monitor gets actual spread; backfill simulates median.
6. **HX-001** (SL12/TP14 lock1 delay12 max96) was based on the buggy-ablation pipeline and needs re-evaluation too.

### What was NOT broken (explicitly checked)
- No lookahead in the HalfTrend / TIA cloud code in triple_v1_2.py — verified j=i-1 for every signal decision, indices match MQ5's `b=i-1`.
- No lookahead in ATR, ADX, Choppiness Index computations (Wilder EWM α=1/n, rolling windows min_periods enforced).
- No multiple-testing correction in exit/regime search (still queued — Phase 5). Results on holdout are single-split and should be treated with caution even after the ER fix.
- No spread leakage — per-bar spread is not yet wired into execution_lab (it still uses a scalar `costs.spread`); costs_with_real_spread uses median observed spread, which is conservative.
- V1.3 MQ5 VirtualBackfill correctly uses `ArraySetAsSeries(r,false)` (oldest-first indexing), matching Python row order.
- Candidate() in the V1.3 ExecutionMonitor correctly computes ER on `b=n-2` (last fully closed bar), not on the forming bar.

---

## EFFICIENT RE-TUNE (correct causal ER, 13s)

A quick threshold sweep with the corrected filter (HX002 exits SL12/TP12/lock1/delay12/trig3/step4/max60) on the **holdout** shows:

| ER≥ | Full WR/PF/mo/DD | Holdout WR/PF/mo/DD/TPM |
|---|---|---|
| 0.10 | 50.9%/1.57/33%/16.6% | **58.9%/2.15/43%/3.5%/58** |
| 0.15 | 51.6%/1.62/32%/15.4% | **59.2%/2.06/34%/4.7%/51** |
| 0.18 | 52.7%/1.68/32%/13.9% | **57.8%/1.79/24%/4.9%/47** |
| 0.20 (old buggy RC1) | 51.4%/1.66/30%/16.2% | 54.8%/1.61/19%/5.0%/43 |
| 0.25 | 50.8%/1.70/27%/14.0% | 50.0%/1.40/11%/6.8%/35 |

ER=0.15 is the best on raw holdout numbers. **BUT this is still single-split selection on the same 20-day holdout** and will overfit — full walk-forward with corrected filters plus MQ5 parity must be run before any new RC is declared. The sweep is documented here as an observation, NOT promoted to a new candidate.

### Next engineering action
1. Run corrected walk-forward (regime_filter_refined.py with the now-fixed apply_filter_mask) across all candidate ER thresholds AND the original non-ER HX001/HX002 exits, on 4+ folds Sep25→Jun23 + the 2025-01→Aug bootstrap.
2. Pick candidate(s) that satisfy WF min-fold WR≥48%/PF≥1.3 AND holdout WR≥53%/PF≥1.4/mo≥10%/DD<15%/TPM 25-75.
3. Update the V1.3 MQ5 files' InpErMin default (and corresponding Python V1_3_PARAMS), re-run V1.2.2 parity to confirm no drift, then promote to PARITY_PENDING.
4. Only THEN ask user to run V1.3 VirtualBackfill for parity reconciliation.

Do NOT ask the user to run MT5 tests with the current ER=0.20 V1.3 files — the threshold is wrong.

---

## Workspace state after audit
- quantforge/ total: ~30 MB (unchanged; net −100 KB from .bak + __pycache__ removal)
- research/cache/: exit_matrix_cache.json (516 KB, still valid — exit_matrix_fast uses frozen V1.2.2 signals with NO ER filter, so unaffected); buggy regime cache renamed
- Dashboard running: pid 2315, port 8000
- No background sweeps running
- V1.2.2 golden parity: PASSED
- V1.3-RC1 (HX-004): marked INVALID (lookahead) pending corrected re-tune

---

## Decision log entry (appended)
`2026-08-12: CRITICAL_AUDIT_ER_LOOKAHEAD_FOUND` — ER filter in _apply_er_filter and apply_filter_mask leaked 1 bar (entry bar close), inflating V1.3-RC1 WR 51.4%→55.5%/PF 1.66→1.91 and hiding DD 16.2%. Fixed via shift(1); cache renamed; V1.3.0-RC1 downgraded to INVALID pending corrected re-tune. V1.2.2 parity preserved at 0 drift.
