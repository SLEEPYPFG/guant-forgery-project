# V8 LIVE — consolidated research package

## Source
- Pine source: `research/indicators/original/V8_BT.pine` and supplied V8 LIVE source
- Canonical internal trace: `reports/indicator_audits/V8_LIVE_signal_trace.csv`
- Source parity status: `SIGNAL_REPRODUCED_INTERNAL; external Pine/MT5 trace pending`

## Current best research configuration
- V8 LIVE causal entry stream with clock blackout
- Quality score >=4
- Entry extension <=1 ATR from EMA20
- SL16 / target16 runner activation
- 20/80 barbell for balances where feasible
- +1 point lock after target
- step trail (+3 trigger / +4 step), delay 5
- ignore opposite signal while position is active
- maximum hold 72 M5 bars

## Historical LiteFinance mock result (0.75% risk, barbell feasible form)
- 12.58% monthly net
- 8.38% max DD
- 50.3% WR
- PF 1.58
- 64.7 TPM
- 2x/3x mock stress remains positive

## Account-specific result ($1,000 single unit form)
- Minimum-lot modeled risk: ~1.603% with SL16
- Pure recent holdout, 1x cost: 27.06% monthly period rate, DD 7.28%, WR 43.8%, PF 1.45, 80 trades
- Result remains research-only due to <45% WR and >75 TPM.

## Decision
**Not a live strategy. Strong research candidate only.**

It needs before paper-demo eligibility:
1. LiteFinance terminal symbol metadata and point/tick verification.
2. Explicit Pine alert timestamp comparison with canonical CSV trace.
3. Exact trade-level MT5 demo reconciliation.
4. Longer forward sample; current pure holdout is about one month.
5. A risk/quality response for low-quality windows (especially June 2025).

## Rejected V8 variants
- Single fixed 16/16 exit
- ATR runner trail
- tested structural runner trails
- immediate or 7-bar delay relative to delay 5
- exit-on-opposite and queued reversal
- generic cooldown as primary quality tool

## Project integration status
- V8 signal and execution forms are registered in source inventory.
- LiteFinance mock profile and balance feasibility tuner are connected.
- V8 remains a benchmark candidate when deep-diving M15B Bollinger/EMA and later indicator sources.
