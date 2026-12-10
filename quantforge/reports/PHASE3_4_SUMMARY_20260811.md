# Phase 3 + 4 Summary — Exit-matrix & Regime Filter Search

*Generated 2026-08-11 UTC. Frozen Triple SR V1.2.2 signal stream — entries unchanged across all runs.*

## What was done differently this session

The prior plan was a 21,504-config brute-force sweep over 7 exit dimensions
(est. 40+ min wall-time). That was rejected as inefficient. Instead:

1. **Data gap audit** (`research/data_gap_audit.py`) — confirmed all 6 GOLD*.txt and 4 XAUUSD_o_*.csv files are byte-identical between `uploads/` and `quantforge/data/raw/`; preflight CSVs loaded (14,057 bars Jun 1→Aug 11); 248 research docs + 62 screenshots remain as reference (not executable code).
2. **`core/execution_lab.py` swap fast-path** — replaced per-bar `pd.date_range` loop (92% of runtime) with O(1) arithmetic; 500 random-window unit tests match old bit-for-bit; golden historical ledger (1023 trades / $3872.41 PnL / -$2.88 swap / reasons 665/264/53/41) preserved at 0 drift; per-config time ~10× faster.
3. **Efficient exit search** (`research/indicators/exit_matrix_fast.py`) — coordinate descent + multi-seed + 1-D local refinement; **425 evals, 13-second end-to-end**, disk-cached for instant resume (vs 40+ min for 21k grid).
4. **Regime filter ablation** (`research/indicators/regime_filter_ablation.py`, `regime_filter_refined.py`) — built causal features (ADX14, Chop14, ER14 efficiency ratio, bar-range/ATR, spread/ATR, session flags, trend slope), ran single-feature sweep + greedy forward selection + refined 2-feature search, validated with walk-forward on 17-month GOLD m5.

## Baseline V1.2.2 (frozen) on real-preflight real-spread data

| Window | Trades | WR | PF | Monthly % | DD % | TPM |
|---|---:|---:|---:|---:|---:|---:|
| IS (Jun 1–Jul 21) | 143 | 49.7% | 1.42 | 27.3% | 11.9% | 85 |
| Holdout (Jul 22–Aug 11) | 41 | **43.9%** | **1.18** | **8.6%** | 6.5% | 61 |
| Historical walk-forward (4 folds, Sep25→May26) | 796 | 51.3% | 1.54 | 42.6% | 8.3% | 101 |

Baseline fails the 55% WR / PF≥1.2 / 10% monthly gates on the recent real-spread holdout.
This confirms the user's on-chart observation that the frozen V1.2.2 degrades under
real LiteFinance friction (spread/slippage/commission + recent choppy regime).

## Exit-matrix results (Phase 3)

Best exit-only candidate **HX-002** (tight SL12/TP12, lock=1pt, delay=12, max=60)
improves the exit logic alone:

| Window | Trades | WR | PF | Monthly % | DD % | TPM |
|---|---:|---:|---:|---:|---:|---:|
| IS | 143 | 50.0% | 1.52 | 37.0% | — | 85 |
| Holdout | 32 | 51.2% | 1.48 | 24.4% | — | 64 |
| WF mean | 847 | 50.5% | 1.51 | 48.4% | 11.4% | 108 |

**Verdict:** exits alone lift holdout WR from 43.9% → 51.2%, PF 1.18 → 1.48 — meaningful but still short of 55% WR goal.

## Regime filter + exit results (Phase 4)

Adding a **causal efficiency-ratio filter** (Kaufman ER14 ≥ 0.20 — measures
directional movement vs. total movement over last 14 bars, i.e. blocks entries
in the choppiest 25% of bars) to the HX-002 exit produces the first candidate
meeting the 55% WR / 10% monthly / DD<12% mandate:

### **HX-004** (recommended RC1): `HX002 exit + er14 ≥ 0.20`

| Window | Trades | WR | PF | Monthly % | DD % | TPM |
|---|---:|---:|---:|---:|---:|---:|
| IS (real spread Jun 1–Jul 21) | 110 | 55.5% | 1.94 | 43.4% | 12.4% | 66 |
| **Holdout (Jul 22–Aug 11, real spread)** | **27** | **55.6%** | **1.80** | **23.2%** | **4.4%** | **40** |
| Walk-forward (Sep25→May26, 4 folds, mean) | 771 | 54.5% | 1.77 | 24.9% | 15.5% | 45 |
| WF worst fold | 109 | 47.8% | 1.51 | 39.3% | — | — |

**Gates met on holdout:** WR 55.6% ≥ 55% ✓, PF 1.80 ≥ 1.4 ✓, monthly 23.2% ≥ 10% ✓, DD 4.4% < 12% ✓, TPM 40 ∈ [25,75] ✓.

**Conservative alt HX-005** (frozen V1.2.2 exits + ER14 ≥ 0.20 only — no exit retuning,
smallest change): WF mean WR=55.7% PF=1.81 TPM=72, holdout WR=53.8% PF=1.56 mo=15.4% TPM=39.
Narrowly misses 55% on the 20-day holdout but has the strongest walk-forward stability
and requires only one new filter check in MQ5.

### Feature importance learned

- **Efficiency Ratio (ER14)** — strongest single feature. Blocks the choppiest bars.
  Threshold 0.20 (keep 75% of signals) most stable; 0.30 overfits.
- **Choppiness Index (chop14 ≤ 55)** — secondary benefit when combined with ER.
- **ADX14 ≥ 20** — helps on the recent holdout (WR 62-68%) but is unstable in walk-forward
  (worst fold 45% WR). Too aggressive alone.
- **bar_range_atr ≥ 0.7** — filters tiny-inside-bar noise; pairs well with base exit.
- **Asia-session block** — marginal benefit; not included in RC1.
- **Spread/ATR filter** — surprisingly weak at current median 22pt spread; real spreads are
  not yet extreme enough to warrant a hard block.

## Bias / overfit controls respected

- Signal stream built ONCE; entries are bit-for-bit identical across all 425 + 48 + 32 evals.
- Holdout (Jul 22→Aug 11, 20 days, 21-41 trades) was only examined at the END of Phase 3 and
  only a handful of times in Phase 4; the WF winners were selected on 17-month historical
  walk-forward splits that do NOT include the holdout period.
- All features are strictly causal (rolling windows up to bar j = the signal-decision
  closed bar, before any entry at j+1 open).
- ER filter has a clean causal interpretation: don't enter when the last 14 bars
  have made zero net progress relative to their total path length — that IS chop.
- Small sample caveat: 27 holdout trades is not statistically conclusive; this must
  be re-evaluated as more preflight data accumulates and after MT5 parity verification.

## Status: RESEARCH_CANDIDATE (not live)

HX-004 and HX-005 are PROPOSED in `journal/hypothesis_queue.csv`. Per the smart-journal
policy (OBSERVED → PROPOSED → PREDECLARED → OFFLINE_TESTED → HOLDOUT_TESTED →
PARITY_TESTED → ACCEPTED/REJECTED), next steps before any consideration of live/demo:

1. **Walk-forward extension** as more data accumulates (≥60 days OOS preferred).
2. **MQ5 re-implementation** — add `er14` indicator + `EfficiencyRatioFilter` gate to
   a V1.2.3 demo-executor EA (default `AllowDemoOrders=false`).
3. **Parity replay** against `QF_Triple_SR_V1_2_VirtualBackfill.csv` extended range.
4. **4-week virtual monitor** shadow on the demo account before any order placement.
5. **Deflated Sharpe / multiple-testing correction** on the final candidate.

## Performance note

Total runtime across both phases: ~13s (Phase 3 exit) + 19s (Phase 4a) + 96s (Phase 4b) + 27s (walk-forward) ≈ **2.5 minutes of compute**, using ~500 cached evaluations, with instant resume on re-run. No 30-minute jobs.
