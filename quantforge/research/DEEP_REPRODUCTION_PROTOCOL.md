# Deep reproduction and attribution protocol

## Why this is necessary
An indicator can appear profitable in one test and unprofitable in another because the tests may differ in any of these non-equivalent areas:
- signal timing (current close vs confirmed close vs next open);
- source implementation or default inputs;
- higher-timeframe availability;
- current-bar vs prior-bar movement/ADX/chop values;
- stop/target/partial/trail logic;
- same-bar stop/target/trailing ordering;
- whether signals are suppressed while a position is open;
- broker spread, slippage, commissions, lot step and symbol digit conversion;
- data source, timezone, gaps and session filtering;
- compounding/fixed-risk and drawdown halts.

First-pass results only used a single canonical ATR exit model. They are not a substitute for source-equivalent reproduction.

## Deep test sequence for each supplied indicator

### 1. Source and configuration capture
- Save source hash and every default setting.
- Separate visual-only inputs from inputs that affect signals/exits.
- Flag dead inputs, static dashboard claims and non-strategy code.

### 2. Signal equivalence layer
Create three signal streams:
1. **Source-equivalent historical stream** — closest legal reproduction of stated Pine timing.
2. **Strict causal stream** — all inputs fixed at close t-1, order eligible at open t.
3. **Stress-lag stream** — one additional completed bar delay.

Compare count, timestamps and side. A Pine export of timestamps/side from TradingView will be the final parity oracle.

### 3. Execution attribution matrix
Keep the same signal stream while testing all disclosed execution models:
- source-stated fixed SL/TP;
- source-stated unit split and BE/trail;
- actual barbell quantity/P&L ledger;
- conservative stop-first bar ambiguity;
- no retroactive same-bar trail fill;
- no-position / cooldown / controlled reversal state.

### 4. Friction and broker calibration
- Derive spread distribution from supplied `SPREAD` columns using actual LiteFinance symbol digits/tick size.
- Test normal, 2x, 3x and event-stress friction.
- Record commission, swap assumption and minimum lot rounding explicitly.

### 5. Validation layers
- causal mutation test;
- separate in-sample and untouched out-of-sample periods;
- recent June–July 2026 XAUUSD holdout;
- adverse gap handling;
- trade ledger reconciliation;
- parameter neighborhood, not peak-only reporting;
- matched-frequency naive/random baseline.

## Output categories
- `source_reproduced` — source behavior matches a provided TradingView/MT5 signal export.
- `causal_candidate` — source-equivalent behavior remains viable under next-bar, cost-aware replay.
- `execution_sensitive` — edge relies materially on optimistic fill/order assumptions.
- `invalidated` — a causal or accounting fault explains the result.
- `inconclusive` — exact parity data is required.

No indicator is called profitable or unprofitable until this protocol is complete.
