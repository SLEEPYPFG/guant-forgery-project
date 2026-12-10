# V8 quality-first candidate — stress and holdout

## Candidate
- V8 LIVE causal entry stream with clock blackout
- quality score >=4
- entry only where completed-bar EMA20 extension <=1 ATR
- fixed SL16 / Unit-A TP16
- 20/80 barbell, Unit-B lock +1 point after Unit-A fill
- Unit-B step trail delayed 5 bars
- 72-bar time cap, one total position, fixed 0.75% risk

## Cost stress

| Cost | Monthly net | DD | WR | PF | TPM |
|---:|---:|---:|---:|---:|---:|
| 1x | 10.97% | 10.67% | 47.0% | 1.54 | 67.7 |
| 2x | 9.57% | 12.29% | 45.4% | 1.46 | 67.6 |
| 3x | 7.86% | 15.21% | 44.1% | 1.36 | 67.4 |

## Pure recent holdout: 2026-06-23 to 2026-07-21

| Trades | Monthly net | DD | WR | PF | TPM |
|---:|---:|---:|---:|---:|---:|
| 80 | 8.78% | 4.36% | 43.8% | 1.31 | 85.7 |

## Acceptance decision
`RESEARCH_CANDIDATE — NOT PAPER-DEMO ELIGIBLE`

It is the first V8-derived profile to meet the 10% net monthly target in the full historical data while keeping trades/month within the normal-cost maximum and drawdown <=15%. It remains unpromoted because the pure holdout is below target, below the 45% WR floor, has only 80 trades, and exceeds the 75 TPM limit.

## What improved
The EMA extension filter reduced signals from 3,328 to 1,474, increased WR from 40.4% to 47.0%, reduced frequency to 67.7 TPM and preserved PF 1.54. The 5-bar delay was the best of the tested exit delays.

## Next experiments
- Test a dynamic risk reduction rather than a new entry filter when extension quality is marginal.
- Test structural runner trail using confirmed swing points; avoid parameter sweeps until the holdout is expanded.
- Reconcile this profile against a TradingView strategy export before further optimisation.
