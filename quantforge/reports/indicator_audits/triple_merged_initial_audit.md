# Triple Merged MTF — initial audit and chart-TF test

## First test scope
The selectable MTF TIA was set to chart timeframe for this first result. MTF behavior is **not certified** until a prior-completed-HTF parity test is implemented.

| Signals | Closed trades | Return | Max DD | WR | PF |
|---:|---:|---:|---:|---:|---:|
| 1,363 | 686 | -15.81% | 20.29% | 31.9% | 0.92 |

Result: do not promote this complete triple-confluence entry set.

## MTF / Pine issues
1. The `non_repaint` option merely changes `request.security` lookahead. For strict lower-timeframe parity, the TIA expression must be based on the **prior fully confirmed HTF value** and a precisely documented mapping policy. `lookahead_off` alone is not an adequate parity contract.
2. Turning `non_repaint` off explicitly enables `lookahead_on`; this mode must never be used for validation or trading signals.
3. Heikin-Ashi data are acceptable as an indicator input only; fills must always use standard symbol OHLC and broker prices.
4. `tia_trend` divides by `tia_h - tia_l` without a zero guard.
5. TIA/dual-HalfTrend conditions use current bar body and cloud values. They must be closed-bar conditions, followed by next-bar execution.
6. `f_halftrend()` uses persistent function-local state for two calls. Pine's state isolation across function invocations must be verified with explicit test vectors before claiming independent HT1/HT2 behavior.
7. The script exposes exit and cloud stop values, but no executable strategy/order/partial/fill ledger exists.

## Useful components retained for individual tests
- EMA/ALMA/HMA TIA formulation on standard OHLC and Heikin-Ashi-derived indicator values
- dual HalfTrend concept
- movement gate
- cloud-border stop hypothesis

## Status
`REJECTED_AS_COMBINED_CANDIDATE; COMPONENT_ABLATION_ONLY`
