# Data freshness and next phase — August 2026

## Evidence boundary

- Supplied raw LiteFinance OHLC files provide historical research through approximately **2026-07-21 broker server time** (UTC+3), now normalized to UTC in V1.2 modules.
- User-run MT5 backfills demonstrate signal calculations on broker M5 history through **2026-08-10**.
- The August backfill is a candidate-signal trace, not a broker execution ledger. It cannot establish August P&L, drawdown, spread cost or swap outcome.

## What is now frozen

`Triple SR V1.2 signal layer`:

- XAUUSD_o M5;
- chart-timeframe HA/TIA EMA52;
- HT2 and HT4;
- movement >20;
- TIA extension <=1.5 ATR;
- quality before one-entry-per-state gate;
- closed-bar decision / next-bar eligibility;
- raw broker timestamps server UTC+3 normalized to UTC;
- proposed 20:55 UTC rollover entry suppression/flat execution policy.

## Next phase: virtual execution parity

A read-only virtual-execution monitor will process new broker M5 bars and write intended lifecycle records:

- signal candidate accepted/rejected under one-position state;
- virtual entry;
- stop/target-touch ordering using the pessimistic stop-first rule;
- runner activation and delayed trail;
- maximum 72-bar exit;
- rollover-flat exit at broker server 23:55;
- commission/swap/spread assumptions and event reasons.

It will not submit broker orders. After sufficient virtual trades, its ledger can be reconciled with the Python V1.2 ledger. Only after that execution layer passes will a four-week demo-order decision be considered.

## Symmetry requirement

V8 receives the same virtual-monitor infrastructure after its time-dependent blackout is recalculated under the corrected UTC+3 raw-export convention. No candidate is promoted based on an older timing interpretation.
