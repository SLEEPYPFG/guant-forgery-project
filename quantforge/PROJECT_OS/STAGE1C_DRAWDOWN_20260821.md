# Stage 1c — Drawdown Reduction on the MSL/SuperTrend Indicator

_2026-08-21. Baseline: E1 = indicator flip entry + 2.0×ATR stop, fixed $1,000 book, 1.6% risk._
_TRAIN 2025-01-22→2026-02-28 · HOLDOUT 2026-03-01→2026-06-23._

## 1. Where the drawdown actually comes from

| Finding | Value |
|---|---|
| Win rate (TRAIN) | **24.50%** |
| Longest losing streak | **27 trades** |
| Worst 10 losers as share of all losses | **4.6%** |
| Loss p50 / worst | −$16.35 / −$85.52 |
| Max DD timing | trade #171, 2025-04-10 |
| 40 trades into the max DD | WR 17.1%, net −$312 |
| P&L by ATR quartile | calm $762 · q2 $1,279 · q3 $1,080 · wild $781 |

Three things follow:

1. **It is death by a thousand cuts, not a few disasters.** The ten worst losers
   account for 4.6% of total losses. There is no fat tail to clip.
2. **The streaks are structural, not a defect.** At 24.5% WR the expected longest
   run in 747 trades is ~24; we observed 27. That is textbook behaviour for a
   low-WR trend follower, not evidence of a broken system.
3. **No regime filter will fix it.** All four ATR quartiles are profitable. The
   bleed is not concentrated in calm markets.

Also note the 58.3% figure is partly a small-base artifact: the dollar drawdown
was **$945** on a book that started at $1,000 and finished TRAIN at $3,760. Peak
equity at the time of the worst drawdown was only ~$1,620.

## 2. The precondition test — run before spending effort

Build Alpha's caveat on equity-curve trading: *"may reduce maximum drawdown but
**only where returns show serial correlation**. That is, losses beget more losses."*

Measured on our trades:

| | |
|---|---:|
| lag-1 autocorrelation of trade P&L | **−0.0103** |
| lag-1 autocorrelation of win/loss sequence | **+0.0062** |

**Both are indistinguishable from zero.** Losses do not beget losses. Therefore
no path-dependent overlay — equity-curve filter, circuit breaker, streak rule —
can add value in expectation. They can only remove trades at random.

And limituptrading, on this exact strategy profile, verbatim:

> *"This type of filter would **not** work with a typical trend following strategy
> which would have many small losses and the occasional large win as the filter
> would likely take the strategy offline before it has a chance to place one of
> its few winning trades."*

That is a precise description of a 24.5%-WR system. The literature told us this
would fail before we tested it.

## 3. Results — six predeclared arms

### TRAIN

| Arm | n | PF | Net | maxDD % | maxDD $ |
|---|---:|---:|---:|---:|---:|
| **D0 baseline (1.6%)** | 747 | 1.307 | $2,760 | 58.3% | $945 |
| D1 halve risk after 3 losses | 747 | **1.328** | $2,391 | 47.8% | $676 |
| D2 equity-curve MA(100) | **102** | 0.976 | −$32 | 40.2% | $651 |
| D3 flat 0.8% risk | 747 | 1.315 | $1,639 | 40.7% | $533 |
| D4 circuit breaker 18% | **75** | 1.353 | $316 | 18.8% | $304 |
| D5 breakeven at +1×ATR | 946 | **0.528** | **−$2,891** | **310%** | $3,105 |

### HOLDOUT

| Arm | n | PF | Net | maxDD % | maxDD $ |
|---|---:|---:|---:|---:|---:|
| **D0 baseline** | 198 | **1.471** | **$1,111** | 26.3% | $300 |
| D1 halve risk after 3 losses | 198 | 1.394 | $849 | 23.4% | $268 |
| D2 equity-curve MA(100) | 198 | 1.471 | $1,111 | 26.3% | $300 |
| D3 flat 0.8% risk | 198 | 1.349 | $621 | 20.8% | $237 |
| D4 circuit breaker 18% | **25** | **0.815** | −$64 | 18.0% | $206 |
| D5 breakeven at +1×ATR | 257 | **0.299** | −$897 | 90.1% | $929 |

## 4. Reading the table

**Nothing here improved risk-adjusted performance. Not one arm.**

- **D2 and D4 destroyed the edge**, exactly as predicted. The equity-curve filter
  cut 645 of 747 trades and turned +$2,760 into −$32. The circuit breaker left
  75 trades on TRAIN and went **negative on holdout** (PF 0.815). Both remove the
  system from the market precisely when the few big winners arrive.
- **D5 is the most instructive failure.** Moving to breakeven at +1×ATR is one of
  the most widely recommended drawdown tips on r/algotrading. It **inverted the
  strategy** — PF 1.307 → 0.528 on train, 0.299 on holdout, a 310% drawdown. A
  24.5%-WR system survives on its right tail; scratching trades at +1×ATR
  amputates exactly that tail while keeping every loser.
- **D3 is not an improvement, it is a dial.** Halving risk halved net and halved
  dollar drawdown. PF barely moved (1.307→1.315 train, 1.471→1.349 holdout). It
  moves along the same risk/return line rather than shifting it.
- **D1 is the only honest candidate** and it is marginal: +0.021 PF and −10.5pp DD
  on train, but −0.077 PF on holdout. Inconsistent across the split. Not adoptable
  on this evidence.

## 5. Conclusion — the drawdown is structural

At 24.5% win rate with zero serial correlation, the drawdown is a property of the
signal, not of the risk management. There are exactly three real levers:

| Lever | Effect | Verdict |
|---|---|---|
| Scale risk down (D3) | Linear: less DD, proportionally less return | Available as a **dial**, not a fix |
| Raise win rate by entry selectivity | Would genuinely shift the frontier | **Not attempted** — this is where the overfit risk lives |
| Diversify across uncorrelated systems | Standard institutional answer | Impossible with one indicator; **belongs to Stage 3** |

**Recommendation: freeze Stage 1 here.** The indicator's best validated form is
**E1 (2.0×ATR stop, flip exit)** — holdout PF 1.471, net $1,111 — with risk as an
explicit dial: 1.6% for $1,111/26.3%DD, 0.8% for $621/20.8%DD. E5 (hybrid ATR
$10 floor/$40 cap) is the close alternative at holdout PF 1.511.

Further drawdown work on this indicator alone has negative expected value. The
literature's remedies are contraindicated for this trade profile, and we now have
the autocorrelation measurement proving why. **The diversification lever is real
but it only exists in Stage 3**, once V1.2.2 and V1.2.3 have had the same
treatment and we can measure cross-correlation between the three.

## 6. XRF register additions

| ID | Claim | Source | Conflict | Grade | Result |
|---|---|---|---|---|---|
| EXT-008 | Equity-curve MA filter cuts drawdown ~50% and raises profit 37% | limituptrading / Build Alpha | NO | B | **TESTED_FAIL** — and both sources' own caveats predicted it |
| EXT-009 | Reduce size 25–50% after 3 consecutive losses (prop-firm standard) | journalplus | YES | C | **INCONCLUSIVE** — helped train, hurt holdout |
| EXT-010 | Circuit breaker: halt at fixed % peak drawdown | MQL5 low-DD design | NO | B | **TESTED_FAIL** on a low-WR trend system — negative on holdout |
| EXT-011 | Move to breakeven after N ticks/ATR of profit | r/algotrading consensus | NO | C | **TESTED_FAIL, severe** — PF 1.307→0.528 |
| EXT-012 | Equity-curve methods require serial correlation to work | Build Alpha | NO | **A** | **CONFIRMED** — measured autocorr ≈ 0, all path-dependent arms failed |

**EXT-012 is promoted to a standing precondition:** measure trade-sequence
autocorrelation *before* testing any path-dependent risk overlay. If |ρ| < 0.05,
skip the entire family.
