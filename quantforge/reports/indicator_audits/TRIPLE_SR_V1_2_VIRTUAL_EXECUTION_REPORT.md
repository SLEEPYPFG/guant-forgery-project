# Triple SR V1.2 — broker-calibrated virtual execution reference

## Scope

This is the Python golden virtual ledger for the execution monitor. It uses:

- canonical Triple V1.2 signal stream, validated 156/156 against MT5 broker history;
- broker timestamp normalization (raw server UTC+3 -> UTC);
- `.01`-equivalent account form / 1.6% initial 16-unit stop risk on $1,000;
- SL16, +16 runner activation, +1 lock, delayed 3/4 step trail, 72 M5-bar cap;
- one net position; no opposite-signal reversal;
- stop-first OHLC ambiguity;
- $5/lot/deal commission schedule represented as a $10/lot round-turn ledger charge;
- verified point-mode swap; and
- V1.2 flat at 20:55 UTC rollover policy plus entry suppression at that boundary.

It sends no order and makes no prediction.

## Full supplied historical source

| Signals | Closed trades | Monthly net | DD | WR | PF | TPM | Modeled swap |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,120 | 1,023 | 40.39% | 8.32% | 50.8% | 1.91 | 60.3 | -$2.88 |

Exit mix: 665 stop, 264 stop-first ties, 52 rollover-flat, 42 time exits.

## Recent supplied source

| Signals | Closed trades | Monthly-period net | DD | WR | PF | TPM | Modeled swap |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 156 | 142 | 50.12% | 9.84% | 48.6% | 1.76 | 85.5 | +$0.10 |

The recent source only spans the supplied June–July data and the result is **not** an August performance claim. The 85.5 TPM exceeds the user’s balanced 75-TPM ceiling, so this account-form recent window remains research-only even though its aggregate statistics are positive.

## Status

`VIRTUAL_REFERENCE_LEDGER_READY — MT5 VIRTUAL EXECUTION MONITOR NEXT`

The next MT5 monitor will mirror this state machine without submitting orders. Its output will be compared trade-by-trade with this reference before any demo-order executor is considered.
