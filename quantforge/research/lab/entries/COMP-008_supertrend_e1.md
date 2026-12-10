# COMP-008 — SuperTrend E1 (externally-upgraded MSL indicator)

**Module:** `core/supertrend_e1.py` · **Status:** RESEARCH CANDIDATE (not promoted)
**Origin:** user-supplied Pine "Money Structure Levels [Mehdi Pirhayati]", 2026-08-21
**Governing docs:** `PROJECT_OS/HX009_UPGRADE_CAMPAIGN_20260821.md`,
`PROJECT_OS/STAGE1C_DRAWDOWN_20260821.md`, `PROJECT_OS/06_EXTERNAL_RESEARCH_FILTER.md`

## What it is

SuperTrend ATR(1)×8.0 on hl2; direction flip = entry, opposite flip = exit.
Structural stop at **2.0 × ATR(14)** — sourced from EXT-001, the most-adopted
value in the external literature. **No parameter was swept.** No V1.2.2
component is used.

## Frozen parameters

```
ST_ATR_LENGTH = 1      ST_MULT = 8.0     ST_SFILTER = 1.0
ATR_STOP_MULT = 2.0    ATR_STOP_LENGTH = 14
```

## Measured, through the registered module

| | Full period | TRAIN | HOLDOUT |
|---|---:|---:|---:|
| Trades | 944 | 747 | 198 |
| Win rate | **24.68%** | 24.50% | 25.25% |
| Profit factor | **1.345** | 1.307 | **1.471** |
| Net (fixed $1k, 1.6%) | **$3,902** | $2,760 | $1,111 |
| Max drawdown | **58.3%** ($945) | 58.3% | 26.3% |

Reproduced through `core.supertrend_e1.build()`: 944 / 24.68% / 1.345 / $3,902.26
/ 58.3% — exact match to the campaign figures.

Risk % is a linear dial, not an improvement lever: 0.8% → $2,291 @ 40.7% DD.

## Versus the project baselines, same era, same cost model, fixed $1,000

| | Net | Return | PF | maxDD | WR |
|---|---:|---:|---:|---:|---:|
| MSL as shipped | $98 | 10% | 1.018 | 37.7% | 62.7% |
| **COMP-008 E1** | **$3,902** | **390%** | 1.345 | **58.3%** | 24.7% |
| V1.2.2 vanilla | $3,820 | 382% | **1.503** | **9.1%** | 50.9% |
| V1.2.3 fixed (A2) | **$4,790** | 479% | 1.518 | 13.4% | 51.3% |

**Verdict standalone: rejected.** Matches V1.2.2 on return, ~6× the drawdown.
V1.2.3 on a fixed book beats it on both axes.

## Why it is retained anyway — the structural difference

| | V1.2.2 | COMP-008 E1 |
|---|---:|---:|
| Time in market | **20.1%** of bars | **100%** of bars |
| Median hold | 12 bars (1.0 h) | 62 bars (5.2 h) |
| Trades/month | 0 – 155 (episodic) | 56 – 93 (steady) |
| Monthly P&L correlation | — | **+0.269** |

E1 is a **stop-and-reverse** system: never flat. V1.2.2 is **selective and
episodic**: flat 79.9% of the time, and its monthly trade count swings from 0 to
155. **79.8% of all bars have E1 in a position while V1.2.2 is flat** — most of
E1's P&L is earned in windows V1.2.2 does not trade at all. When both are in the
market they agree on direction 81.1% of the time and oppose 18.9%.

That is the mechanism behind the low correlation, and it is structural rather
than incidental.

50/50 monthly blend: net $3,753, volatility **$269** vs $286 (V1.2.2) and $386
(E1) — lower than either component. 13/17 positive months vs 12/17 for both.
Drawdown 24.6%, so 50/50 is far too heavy; optimal weight is a Stage-3 question.

## Do not

- Do not retune ST_MULT or ATR_STOP_MULT without a version bump and a fresh holdout.
- Do not apply path-dependent drawdown overlays. Trade-sequence autocorrelation
  is **−0.0103**; equity-curve filters (EXT-008), circuit breakers (EXT-010) and
  breakeven stops (EXT-011) were tested and all failed, the last catastrophically
  (PF 1.307 → 0.528).
- Do not combine with V1.2.2/V1.2.3 yet — that is Stage 3, after Stage 2 gives
  both project strategies the same external-research treatment.

## Open

- No MT5 parity test. No walk-forward beyond the single train/holdout split.
- Entry logic never touched — all Stage 1 work was on the risk layer.
- Holdout is 198 trades / 3.8 months.
