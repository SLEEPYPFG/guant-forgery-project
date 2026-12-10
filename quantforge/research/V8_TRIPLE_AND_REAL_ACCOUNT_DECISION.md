# V8, Triple, and real-account shadow-data decision

## 1. V8 provenance and decision

V8 V1.2 was **not designed from Triple**. Its signal ingredients remain V8-derived:

- HalfTrend 2;
- ADX, CHOP and movement;
- V8 clock blackout concept;
- V8 quality/EMA-extension research gate.

What V8 and Triple share is infrastructure, applied intentionally to both:

- server UTC+3 timestamp normalization;
- broker contract, commission, swap and session data;
- one-position/risk accounting;
- conservative OHLC stop-first rule;
- runner/rollover execution tests;
- account `.01` feasibility.

The V8 rejection applies to the **current V8 V1.2 quality/account-form configuration**, not to every imaginable V8 redesign. It should not be silently revived or declared permanently worthless.

Recommendation: do not restart V8 optimization now. Triple has passed broker signal and virtual execution parity, while V8 presently fails the balanced DD/PF/TPM screen after correction. A later V8 cycle must be source-exact, predeclared and independent—not a response to Triple settings.

## 2. Meaning of four weeks

Four weeks is a necessary observational gate, not a final proof of profitability and not a live-launch certificate.

Required sequence:

1. **Four weeks read-only virtual monitor** on broker data.
2. Reconcile candidate, virtual entry/exit, rollover, cost and swap records.
3. If that passes, evaluate whether a separate **demo-order** period is justified.
4. Only then consider a restricted live-risk decision. No automatic promotion occurs.

A four-week result can reject an implementation or expose sensitivity. It cannot prove future profitability across regimes, news, spreads or liquidity conditions.

## 3. Real-account shadow parity

A real account is valuable as a **read-only market-data source**, not as a reason to trade before the research gates pass.

Create a real-account shadow protocol:

- attach only read-only QuantForge audit/virtual-monitor tools to the real `XAUUSD_o` M5 chart;
- run the symbol audit on the real symbol because commission, swaps, contract or suffix can differ from demo;
- run historical signal/virtual backfills on real broker history;
- capture a bounded bid/ask tick-spread sample;
- send generated QF CSVs and QF Experts/Journal rows for reconciliation;
- do not share credentials, account number, personal data, or non-QF terminal logs;
- do not send broker orders from any QuantForge component in this phase.

The real shadow ledger can establish whether demo and real feeds/costs differ. Actual real fills require actual trading; they are not needed before the virtual and demo-order gates pass.

## Current recommendation

- **Active candidate:** Triple V1.2.2, read-only virtual observation only.
- **V8:** archived/research branch pending a separate source-exact redesign protocol.
- **Real account:** use for read-only shadow data and parity, not live execution.
