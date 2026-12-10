# Indicator Assessment — "Money Structure Levels [Mehdi Pirhayati]"

_Session 2026-08-21. Source: `uploads/New Text Document.txt` (31 KB, Pine v5)._
_Status: **PRE-SCREENED, NOT BACKTESTED**. See §5 for why._

## 1. What it actually is

Eleven labelled sections, but only one produces a tradeable entry:

| Section | What it is | Tradeable? |
|---|---|---|
| ① Supertrend (`st_`) | SuperTrend, ATR(10) × 3.0 on hl2 | signal, cosmetic overlay |
| **Core calculation** | **SuperTrend, ATR(1) × 8.0 on hl2** → `dir` flip → the LONG/SHORT labels | **yes — this is the engine** |
| SMC | BOS/CHoCH from `ta.pivothigh/low(10,10)` | drawing only |
| Trend Cloud / Ribbon | Vortex + EMA ribbon | cosmetic |
| Trap Detector, Top/Bottom | WaveTrend cross | cosmetic markers |
| Auto Risk Mgmt v1/v2 | fixed-% TP/SL levels | display only |

Stripped of decoration, **the entry engine is a SuperTrend.** Lines 107–121:

```pine
atr      = mult * ta.atr(length)        // mult=8, length=1  ->  8 x TR of one bar
longStop = hl2 - atr * SFilter
dir     := dir==-1 and close > shortStopPrev ? 1 : dir==1 and close < longStopPrev ? -1 : dir
```

That is the same family as the **dual HalfTrend (fast 2 / slow 4)** already frozen
inside V1.2.2 — an ATR-channel trend-flip. It is a reparameterisation of a
component the system already runs, not a new class of information.

## 2. Two causality defects

**a. The plotted signal repaints on the forming bar.** Line 118 computes `dir`
from the **current** `close`, while `longCond` (line 120) correctly uses
`close[1]` and `shortStopPrev`. The LONG/SHORT labels at lines 286–287 are driven
by `dir`, not `longCond`. So the arrow you see on the live bar can appear and
vanish before that bar closes. On closed bars it is fine — but anyone eyeballing
it live is seeing a signal that is not final.

**b. SMC structure confirms 10 bars late.** `ta.pivothigh(high, 10, 10)` cannot
resolve until 10 bars after the pivot. Pine draws it back at the pivot bar, which
is visually honest but a trap for porting: a naive backtest that reads "BOS at
bar X" is using information unavailable until X+10.

This project has been burned by exactly this failure mode three times already —
`CRITICAL_BUG_REPORT_MSI_LOOKAHEAD.txt`, the quarantined
`regime_filter_cache_BUGGY_LOOKAHEAD_20260812.json`, and HX-004/HX-005, both
invalidated by a **one-bar** ER lookahead after posting WR 55.6% / PF 1.80.

## 3. Orthogonality pre-screen (run on the canonical 100,022-bar set)

The cheap question before any backtest: does it know anything V1.2.2 does not?

| Signal | Direction flips | Agrees with V1.2.2 entry direction |
|---|---:|---:|
| Core SuperTrend ATR(1)×8 | 1,255 (~1 per 6.6 h) | **72.7%** (816/1122) |
| Second SuperTrend ATR(10)×3 | 2,664 (~1 per 3.1 h) | **89.1%** (1000/1122) |
| The two SuperTrends vs each other | — | 73.0% of bars |

Chance agreement is ~50%.

- **The ATR(10)×3 SuperTrend is effectively redundant** — 89.1% agreement with
  signals V1.2.2 already generates. Adding it buys almost nothing.
- **The ATR(1)×8 core is partially independent** — 72.7%, so it disagrees on
  ~27% of entries. That is genuinely non-trivial and is roughly the same order of
  independence the existing conviction layer (`trend_ali` + `ravand`) exploits.

So: not worthless, but structurally it would be a **fourth trend filter stacked
on a system that already has three**, and its most likely use is as another
tier-gate — the exact architecture already built and already only marginally
profitable (Tier-B block = +$101 on fixed sizing).

## 4. Prior track record on this exact move

Every indicator/filter added to Triple SR since 2026-08-11 has failed:

| ID | Candidate | Outcome |
|---|---|---|
| HX-004 | ER filter + tight exits | `INVALID_LOOKAHEAD_FOUND` |
| HX-005 | ER filter only | `INVALID_LOOKAHEAD_FOUND` |
| HX-006 | Causally-corrected ER re-tune | `TESTED_FAILS_WF` — "overfit to the trending Jun–Aug window" |
| HX-007 | Frozen V1.2.2, no filter | **`PARITY_READY`** — the only survivor |

The recorded conclusion: *"FROZEN V1.2.2 (no filter) remains the only candidate
passing soft WF gates."* A fourth trend filter deserves a low prior.

## 5. Why I have not backtested it

**Governance D-004 blocks it explicitly:**

> *"New optimization/strategy-selection research is blocked until reconstruction."*
> (trial archaeology, CP-C-014 — still open)

The reason that rule exists is data-snooping control: without a reconstructed
trial count, no DSR/PBO correction can be computed, so any new candidate's
p-value is unknowable. Backtesting this now produces a number that cannot be
trusted or defended.

**And the sequencing is wrong.** Right now: 8 shadow EAs uncompiled, the trading
EA never compiled, parity at 96% with one anchor fix pending, shadow week not
started. Opening an indicator research thread here is precisely what
`core/rabbit_hole_guard.py` exists to prevent.

## 6. Recommendation

**Register, do not chase.** Proposed queue entry:

```
HX-009 | MONEY_STRUCTURE_SUPERTREND
observation      : SuperTrend ATR(1)x8 disagrees with V1.2.2 entry direction on
                   27.3% of 1,122 signals -> partially orthogonal trend filter
proposed_change  : evaluate as a 4th conviction input (tier gate), NOT a
                   standalone entry
risk_of_overfit  : HIGH - 4th trend filter on a 3-filter system; 3 prior
                   filter candidates all failed causal WF
predeclared_test : causal shift(1); 5-fold walk-forward Sep25-Jun26;
                   min-fold PF>=1.2, WR>=48%; holdout untouched
blocked_by       : D-004 (trial archaeology CP-C-014)
status           : PROPOSED_BLOCKED
```

**Unblock order:** finish parity → compile the suite → start the shadow week →
close CP-C-014 → then test HX-009 with a predeclared protocol.

If you want it sooner, the honest cheap version is a **bounded 1-hour ablation**:
add SuperTrend(1,8) agreement as a Tier-A gate on the existing frozen signals and
measure the delta — no re-optimisation, no threshold search, one predeclared
configuration. That sidesteps the data-snooping problem because nothing is tuned.
Say the word and I will run exactly that, once.
