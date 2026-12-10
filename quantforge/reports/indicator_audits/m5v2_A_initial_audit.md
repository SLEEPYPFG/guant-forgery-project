# Indicator intake audit — M5 V2 A

**Source:** `m5v2_A.pine`  
**Role claimed:** M5 trend-entry visualizer using HalfTrend, ADX, Choppiness, movement, session/toxic filters and Donchian breakout proxy.  
**Status:** `RETEST_REQUIRED — not eligible for performance claims`

## Compile and implementation findings
1. The version directive is written `// @version=6`; Pine normally requires `//@version=6`. Verify compilation in TradingView before relying on it.
2. `atrSLMult` is exposed as an input but unused. This is dead configuration and misleading to users.
3. The named "SR Dynamic v2" filter is actually a 20-bar Donchian-breakout proxy, not dynamic pivot-zone S/R. It must be renamed or implemented truthfully.
4. Dashboard return/PF/trade-statistics text is hard-coded and comes from a superseded research lineage. It is not computed by the script and must be removed from any decision display.
5. It is an `indicator()`, not a `strategy()`: there are no broker-emulator orders, no SL/TP, no partial exit, no commission/spread model, and no real balance/risk simulation.

## Causality / parity findings
1. Signal filters mix prior-bar values (`adx[1]`, `chop[1]`) with the current bar `moveRange`, current close breakout and current bar state. This can be acceptable for a signal published **after close**, but not for an order described as entering at `open` of that same bar.
2. `entryP := open` is assigned after current-bar conditions are known. It is visual state only, but would be look-ahead if used as a historical execution price. Canonical implementation must shift the signal and enter at the next bar open.
3. The state model exits only on an opposite HalfTrend regime; comments describe a barbell/trailing system that is not implemented.
4. Toxic hour parsing uses substring matching (`str.contains`); this is fragile. A parsed integer collection or explicit hour comparisons are required.
5. The session/timezone implementation needs a broker/session timezone policy before it can be compared with LiteFinance/MT5.

## What will be retained for retest
- HalfTrend state machine (after parity test against a reference Python implementation)
- ADX and Choppiness gates
- movement filter
- optional next-bar Donchian breakout condition
- one-entry-per-regime / cooldown concept

## Required next steps
- Compile confirmation and source cleanup.
- Canonical Python reimplementation with strict next-bar execution.
- Signal-by-signal parity report for 10,000+ M5 bars.
- Ablation: HT only, +ADX, +CHOP, +movement, +Donchian, +session.
- Cost-aware paper ledger and held-out recent XAUUSD data validation.
