# Deep Research + Upgrade Campaign — "Money Structure Levels" (HX-009)

_2026-08-21. XAUUSD M5, 100,022 bars, 2025-01-22 → 2026-06-23._
_Fixed $1,000 book, no compounding, 1.6% risk/trade. Spread $0.35, slip $0.03, comm $10/RT/lot._
_Design set: 2025-01-22 → 2026-02-28. **Holdout 2026-03-01 → 2026-06-23, touched exactly once.**_

## 1. Diagnosis — why the shipped version fails

Stripped of decoration the engine is a SuperTrend, ATR(1)×8 on hl2. Measured on
raw flip-to-flip with **no** TP and **no** SL:

| Era | Trades | WR | PF | Mean $/oz |
|---|---:|---:|---:|---:|
| TRAIN | 986 | 39.25% | 1.266 | +$2.092 |
| HOLDOUT | 269 | 37.17% | 1.156 | +$2.064 |

**The raw signal has a genuine, stable edge** — 38.8% win rate with positive
expectancy, and the mean per-trade result is near-identical across train and
holdout ($2.092 vs $2.064). That is a textbook low-WR / high-payoff trend
follower.

Now where its edge actually lives:

| | p25 | p50 | p75 | p90 |
|---|---:|---:|---:|---:|
| MFE $/oz | 5.03 | **14.60** | 33.10 | 63.04 |
| MAE $/oz | 5.39 | 10.76 | 20.01 | 31.62 |

Median MFE/MAE = **1.36** — the favourable move genuinely arrives before the pain.

**And here is the defect.** Shipped TP1 = 0.25% ≈ **$9.67/oz — below the median
MFE of $14.60.** It caps the winner before the average trade has finished moving.
60.3% of trades reach it, so you get a flattering 62.7% win rate while the p90
MFE of $63 is thrown away.

> The indicator's own risk management **inverts its own edge**: it converts a
> 38.8%-WR / PF-1.23 trend follower into a 62.7%-WR / PF-1.08 scalper. High win
> rate, no money. Exit design, not signal quality, is what breaks it.

This is also why the author shipped **both** stop-loss options disabled: TP1 at
0.25% against SL at 0.4% is a 0.625:1 payoff needing ~62% accuracy to break even.
Enabling the stop as designed made things worse in testing ($422 → $92).

## 2. Upgrade — five predeclared variants, no grid search

Every variant was declared before running. No thresholds were tuned. The design
came from the MFE/MAE table above: stop below the MAE p75, let the right tail run.

### TRAIN (design set)

| Variant | Trades | WR | PF | Net | maxDD |
|---|---:|---:|---:|---:|---:|
| V0 shipped TP1/2/3, no stop | 493 | 30.63% | **0.888** | **−$504.46** | **85.97%** |
| U1 flip in / flip out, $16 stop | 573 | 34.90% | 1.202 | $856.43 | 34.02% |
| **U2 + V1.2.2 exit engine** | 775 | 44.13% | **1.278** | $1,342.97 | 26.32% |
| U3 + ATR stop 1.5×ATR14 | 955 | 26.49% | 1.195 | $2,211.86 | 86.02% |
| U4 U2 + slow-ST alignment | 764 | 44.63% | 1.226 | $1,067.45 | 25.16% |

Selected on TRAIN by profit factor: **U2**.

### HOLDOUT (opened once, after selection)

| Variant | Trades | WR | PF | Net | maxDD |
|---|---:|---:|---:|---:|---:|
| V0 shipped | 135 | 37.78% | 1.406 | $774.55 | 20.65% |
| U1 | 183 | 26.23% | 1.209 | $390.98 | 21.02% |
| **U2 ← selected** | 254 | **52.36%** | **1.478** | $834.71 | **9.12%** |
| U3 | 268 | 40.67% | 1.478 | $1,208.14 | 15.16% |
| U4 | 252 | 52.38% | 1.475 | $826.97 | 9.12% |

U2 held up out of sample — TRAIN PF 1.278 → HOLDOUT PF 1.478, drawdown 26.3% →
9.1%. **The upgrade is real: PF 1.077 → 1.478, and full-period net $270 → $2,178,
roughly 8×.**

U2 = SuperTrend(1,8) entry + V1.2.2's exit engine (structural $16 stop, runner
activation $16, BE lock +$1, trail delay 5 / trigger $3 / step $4, max-hold 72,
rollover-flat 20:55 UTC).

## 3. The attribution test — and the answer you need

U2 replaces the indicator's exits with V1.2.2's. So which half produced the gain?
Run V1.2.2's **own** entry through the **same** exits:

| Configuration | Trades | Full-period net |
|---|---:|---:|
| V0 — indicator as shipped | 628 | $270.09 |
| U1 — flip in/out + $16 stop | 756 | $1,247.41 |
| **U2 — SuperTrend entry + V1.2.2 exits** | 1,029 | **$2,177.68** |
| U3 — ATR-scaled stop | 1,223 | $3,420.00 |
| **V1.2.2 — its own entry + those same exits** | 1,022 | **$3,819.60** |

**The exit engine did the work.** Holding exits identical, the SuperTrend entry
produces $2,178 where the TIA + dual-HalfTrend entry produces $3,820 — the new
entry is **43% worse** on the same machinery, with more trades.

So the honest conclusion is not "we improved the indicator by 8×". It is:

> Most of what was wrong with this indicator was its exits, and V1.2.2 already
> owns a better exit engine. Once both use it, the SuperTrend entry is clearly
> the inferior signal. There is no version of this that beats what you already run.

## 4. Recommendation

**Do not adopt as a strategy.** After a full evidence-driven upgrade and a clean
holdout, it lands at 57% of V1.2.2's return with no compensating advantage.

Two things worth keeping:

1. **The 27.3% orthogonality still stands.** SuperTrend(1,8) disagrees with
   V1.2.2 entry direction on 306 of 1,122 signals. Its value, if any, is as a
   **confirmation gate** — a fourth conviction input — not as an entry engine.
   That is one bounded ablation, still gated behind D-004 / CP-C-014.
2. **U3 is an open question.** ATR-scaled stops produced the highest full-period
   net ($3,420, closest to benchmark) and PF 1.478 on holdout, but 86% drawdown on
   TRAIN. That instability is disqualifying as-is, yet it hints the fixed $16 stop
   may be mis-scaled now that gold has moved 2,750 → 4,400. **That is a finding
   about V1.2.2, not about this indicator, and it is worth its own investigation.**

## 5. Caveats — read before acting

- Holdout is **3.8 months / 254 trades**. Small. PF *improved* out of sample,
  which usually signals a favourable regime rather than genuine robustness — the
  Mar–Jun 2026 window is the documented HOT regime.
- No walk-forward across multiple folds; no DSR/PBO correction, because the trial
  count is still unreconstructed (CP-C-014). **Treat every number here as
  provisional.**
- Five variants were tested on one holdout. That is five degrees of freedom. The
  selection was made on TRAIN and the holdout opened once, which is the correct
  protocol, but it does not eliminate selection risk.
- D-004 was overridden by explicit user instruction for this campaign. The
  override is recorded; the block otherwise stands.

## 6. Next action

```
NEXT_ACTION: none required on HX-009 — recommend REJECT_AS_STRATEGY.
CARRY FORWARD:
  (a) HX-009b : SuperTrend(1,8) as a 4th conviction gate, one predeclared
                ablation on frozen V1.2.2 signals. Blocked by D-004.
  (b) HX-010  : is the frozen $16 structural stop mis-scaled at gold 4,400?
                Test ATR-proportional stop on V1.2.2 ITSELF. This is the more
                valuable lead and it came out of this campaign.
STILL PENDING: 8 shadow EAs uncompiled; parity anchor re-run outstanding.
```
