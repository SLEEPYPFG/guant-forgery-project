# Triple V1.2 — next phase: broker virtual-execution parity

## Decision

No further entry/exit parameter optimization is permitted in this phase. Triple SR V1.2 is frozen as a **signal rule**, with MT5 signal parity confirmed. It is not approved to place demo orders because the corrected pure holdout remains outside the balanced WR/TPM limits.

## Build next

A read-only MT5 virtual-execution backfill/monitor will use actual `XAUUSD_o` M5 candles to model the frozen account form:

- one virtual `.01` position maximum;
- entry only on confirmed V1.2 candidate when flat;
- initial SL16;
- +16 activation, no partial exit;
- +1 lock;
- delayed 3/4 step trail;
- pessimistic stop-first bar ambiguity;
- 72-bar cap;
- server 23:55 (UTC 20:55) rollover-flat policy;
- point-mode swap/commission assumptions recorded, not hidden;
- virtual lifecycle CSV: signal, accept/reject, entry, stop, activation, trail, rollover exit, time exit, virtual P&L.

It will contain no order API.

## Validation sequence

### Gate 1 — historical execution reproduction
Run the virtual backfill over the June–July broker range already used for the Python reference. Compare virtual entry/exit timestamps, exit reasons and P&L with the Python V1.2 virtual ledger.

### Gate 2 — current broker out-of-sample virtual ledger
Run the same read-only monitor/backfill over broker data after the raw research endpoint. This is the first genuine August out-of-sample execution evidence. It is not a return claim until sufficient time/trades accumulate.

### Gate 3 — four-week virtual observation
Only if Gates 1–2 show no state/cost discrepancy, run a frozen four-week **virtual**, not order-placing, reconciliation period. Laptop downtime is handled with historical broker backfill; no VPS is required.

### Later decision
Only after the virtual ledger is reconciled and four-week results are reviewed do we decide whether a separate demo-order executor is justified. It is not pre-authorized.

## Parallel V8 work

V8 will receive the same virtual-monitor framework. Before that, its historical clock-blackout timing must be recalculated under the confirmed raw-export UTC+3 convention. V8 and Triple will not be stacked on the same XAUUSD risk budget.
