# Entry throttling and order-management test plan

## Problem
Some Bollinger/mean-reversion or breakout indicators can emit repeated same-direction signals across adjacent bars. Treating each alert as a new position causes duplicated exposure, unrealistic backtests, excess friction and distorted drawdown.

## Entry policies to test (identical signal stream, no future data)
1. **First-signal / single-position policy** — open the first valid entry only; ignore all further entries while a position remains open; manage it by stop/target/trail.
2. **Cooldown-only policy** — reject all new entries for N bars after entry; test N = 5, 10, 15 and 20.
3. **Symmetric opposite-signal policy** — inside the N-bar cooldown, reject repeats in the same direction; permit one contrary direction only if the first position has already been closed. Applies equally to BUY→SELL and SELL→BUY.
4. **Explicit reversal policy** — only after closing the current trade on a confirmed opposite signal, allow a new opposite entry on the next bar. Never use same-bar close-and-reverse fills in OHLC testing.

No policy is accepted solely because it lowers reported drawdown. It must be evaluated with actual cost, trade count, held-out period and regime breakdown.

## Order-management comparisons
For the exact same accepted entry stream, compare:
- fixed stop / fixed target;
- ATR stop with floor/ceiling only (not unconstrained ATR); 
- partial at 1R or 1.5R with runner; 
- break-even at 1R; 
- fixed-distance trail; 
- delayed ATR or structure trail;
- time stop; and
- confirmed opposite-signal exit.

## Non-negotiable execution rules
- Signal forms at completed bar *t*; entry occurs at open *t+1*.
- A position is never duplicated while already open unless a separately approved pyramiding model explicitly records total risk.
- If both SL and TP are reachable in one OHLC bar, model SL first.
- Trailing stops changed using a bar's high/low cannot be retroactively filled inside that same bar.
- Every partial exit, remaining quantity, cost and final close must reconcile to total P&L.
