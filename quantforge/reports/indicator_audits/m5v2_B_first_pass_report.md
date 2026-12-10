# M5 V2 B — first causal research result

## Method
- Data: supplied `GOLD m5.txt`, 100,022 validated M5 bars (2025-01-22 to 2026-06-23).
- This is a causal reconstruction: decisions use completed bar *t-1*; confirmed pivot levels become available only after the right-side pivot period; paper entry is at open *t*.
- Execution uses 0.30 spread, 0.10 adverse slippage, 5 USD/lot commission, 0.5% risk and a conservative stop-first tie rule.
- This report does not use the indicator dashboard's hard-coded monthly/PF/WR claims.

## Results

| Variant | Signals | Closed trades | Return | Max DD | Win rate | PF |
|---|---:|---:|---:|---:|---:|---:|
| Base filters; no S/R, session, toxic filters | 13,835 | 642 | -6.62% | 20.26% | 33.6% | 0.97 |
| Base plus London/NY and toxic-hour filters | 3,484 | 197 | -16.75% | 20.40% | 27.9% | 0.74 |
| Full disclosed logic: pivot/Donchian S/R proxy + sessions | 1,045 | 349 | -16.55% | 20.22% | 30.7% | 0.84 |
| S/R proxy, no session/toxic filters | 3,737 | 417 | -2.80% | 20.23% | 35.0% | 0.98 |

## Initial decision
**Reject as a promotion candidate.** No variation was profitable under the first cost-aware causal test. The session/toxic combination sharply reduced activity and worsened performance. The S/R proxy was nearly break-even without session/toxic filtering, but did not demonstrate a robust edge.

## Source implementation issues
- Pine version directive has the same likely `// @version=6` formatting issue as indicator A.
- Dashboard metrics are static text and conflict with the actual code path.
- Many advertised controls are not part of a trading state machine: fixed SL/TP, ATR SL/TP, barbell, BE and trailing values draw boxes but do not execute orders.
- `sr_ChannelW`, `sr_maxnumsr`, and `sr_min_strength` are inputs but do not control the implemented S/R calculation. Pivot values are collected but no clustering/strength/channel-width logic is applied.
- Current-bar `close`, range and directional state are used to plot a signal while the chart text implies an open-price execution. Canonical implementation must keep next-bar execution.
- Toxic-hour parsing is string-substring matching and needs exact integer parsing.

## Next work
This indicator does not currently warrant a full parameter sweep. Its KAMA/ADX/chop components can remain in the component library, but only after clean ablation against the global baseline.
