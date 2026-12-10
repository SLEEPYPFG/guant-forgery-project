# Stage 1d — Chop Filter + Out-of-Era Test (COMP-008 / HX-009)

_2026-08-21. Two tests: the user's chop-filter hypothesis, and the first test of
this engine on data from before 2025._

## 1. Chop filter — your hypothesis, tested

Reverse of V1.2.2's movement filter: take a signal only when the last N bars
moved **less** than $X (range = max high − min low over N bars).

### TRAIN (2025-01-22 → 2026-02-28), baseline PF 1.307 / $2,760 / DD 58.3%

| N | Threshold | Trades | Skipped | WR | PF | Net | DD |
|---|---|---:|---:|---:|---:|---:|---:|
| 10 | < $15 | 504 | 329 | 23.61% | 1.397 | $2,407 | 56.4% |
| **15** | **< $15** | **453** | **394** | 24.06% | **1.498** | **$2,698** | **51.3%** |
| 20 | < $15 | 417 | 443 | 23.02% | 1.465 | $2,364 | 53.3% |
| 15 | < $10 | 267 | 651 | 18.35% | 1.065 | $224 | 64.3% |
| 20 | < $10 | 229 | 703 | 16.16% | **0.827** | −$528 | 67.0% |
| 15 | < $30 | 677 | 101 | 23.34% | 1.224 | $1,817 | 58.3% |

**On TRAIN your hypothesis works.** N=15 / <$15 lifts PF **1.307 → 1.498** while
keeping 98% of the net ($2,698 vs $2,760) on 39% fewer trades, and cuts drawdown
7pp. The $15 threshold is a genuine plateau — it is the peak for N=10, 15 **and**
20 independently, which is more reassuring than a lone spike.

### But two problems

**Problem 1 — the control also improves.** Running the filter the *original*
V1.2.2 direction (range ≥ $X, i.e. trade only in movement) *also* beats baseline:

| N | Threshold | Trades | WR | PF | Net | DD |
|---|---|---:|---:|---:|---:|---:|
| 10 | ≥ $30 | 74 | 32.43% | **1.419** | $439 | **18.6%** |
| 10 | ≥ $20 | 193 | 27.98% | 1.285 | $664 | 26.0% |

Both tails beat the middle. That is the signature of a filter that is mostly just
**reducing trade count**, not selecting quality. It weakens the specific "chop"
reading considerably.

**Problem 2 — the holdout sample collapses.**

| | Trades | WR | PF | Net | DD |
|---|---:|---:|---:|---:|---:|
| HOLDOUT filtered (N=15, <$15) | **37** | 16.22% | 1.808 | $375 | 16.1% |
| HOLDOUT unfiltered | 198 | 25.25% | 1.471 | $1,111 | 26.3% |

PF 1.808 on **37 trades** is not evidence. It keeps 19% of the trades and one
third of the money. Inconclusive, not confirmed.

## 2. Out-of-era test — the decisive result

No M5 data exists before 2025-01-22. But `data/raw/` has **M15 back to 2022-03**
and **M30 / H1 back to 2021-06**. Running the identical engine, split at the same
date, on three independent timeframes:

| Timeframe | Era | Trades | WR | PF | Net | DD |
|---|---|---:|---:|---:|---:|---:|
| **M15** | pre-2025 | 776 | 19.97% | **0.811** | **−$1,815** | 191.0% |
| M15 | 2025-01-22 → | 336 | 25.30% | **1.145** | +$680 | 31.2% |
| **M30** | pre-2025 | 530 | 22.64% | **0.760** | **−$1,498** | 158.9% |
| M30 | 2025-01-22 → | 180 | 25.00% | **1.224** | +$636 | 35.3% |
| **H1** | pre-2025 | 290 | 24.48% | **0.789** | **−$656** | 94.5% |
| H1 | 2025-01-22 → | 96 | 30.21% | **1.142** | +$328 | 49.4% |

**Three independent timeframes. Same split. Same verdict every time: the engine
loses money before 2025 and makes money after.**

Because the split behaves identically across M15, M30 and H1, this is an **era
effect, not a timeframe artifact** — the timeframe is controlled for by the
comparison being within-timeframe.

Gold context: 2021–2024 ranged roughly 1700–2100. 2025–2026 ran 2750 → 4900, one
of the strongest trends in the metal's history.

**The edge is specific to the 2025–2026 gold bull run.**

## 3. This refutes the chop hypothesis

The reasoning was: `stability.evaluate` showed CHOP as the most profitable regime
(+$2,409 of $3,902), so lean into chop.

But 2021–2024 gold *was* the choppy, rangebound era — and the engine posts
**PF 0.76–0.81** there. A genuine chop specialist would have thrived in exactly
that period. It did the opposite.

What `stability.py` labels "CHOP" is a **relative-ATR bucket computed within the
2025–26 sample**. Inside a raging bull market, the calm quartile is still a
strongly trending market by any absolute standard. The regime label was measuring
relative volatility, not market character. My earlier framing of that finding was
misleading and I am correcting it here.

## 4. What this means

For **COMP-008**: it is a trend-following system that requires a strong trend. It
found one in 2025–26. On 4½ years of prior gold it loses. The chop filter tunes
*within* the one favourable era, which is why both directions of the filter
"improve" things — there is no stable signal to select on.

**Recommendation: HX-009 → `TESTED_FAILS_OUT_OF_ERA`.** Do not promote. Do not
spend further effort on entry filters for this engine; the problem is not
selection, it is that the edge does not exist outside one regime.

## 5. The uncomfortable implication for the rest of the project

**V1.2.2 and V1.2.3 were also developed and validated entirely on 2025-01-22 →
2026-06-23 data.** They carry the same era exposure and it has never been tested,
because no pre-2025 M5 data exists.

The out-of-era harness built here works on any timeframe. Before Stage 2 spends
effort improving V1.2.2/V1.2.3, **the same M15/M30/H1 pre-2025 test should be run
on them.** If they also collapse pre-2025, that reframes the entire project —
including the shadow deployment currently queued.

That is now the highest-value open question in the project, and it is cheap to
answer.

## 6. Caveats

- Transferring an M5-tuned engine (ATR(1)×8) to M15/M30/H1 is not a like-for-like
  port; the multiplier was chosen for M5 bar sizes. The within-timeframe era
  split controls for this, but the absolute PF values on higher timeframes should
  not be compared to M5 values.
- Pre-2025 spread/commission assumptions are carried over unchanged; real
  2021–2024 gold spreads were likely different.
- `data/raw/GOLD m1.txt` only covers 2026-03 onward, so no M1 cross-check.
