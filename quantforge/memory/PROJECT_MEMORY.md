# QuantForge Research Lab — persistent project memory

## Mission
Build a portable causal research engine that accepts an indicator/strategy, audits it, reconstructs its signal rules, tests execution/account feasibility, validates broker/Pine/MT5 parity, and produces a controlled paper/demo candidate. It is research-only and never promises profitability.

## Non-negotiable rules
- completed bar decision → earliest next-bar entry;
- one net risk budget/position by default;
- stop wins OHLC stop/target ties;
- no trail tightening filled retroactively in the same bar;
- no static dashboard performance claims;
- no hidden strategy modification during frozen observation;
- no live broker order capability in audit/virtual tools.

## Broker calibration confirmed
- Account context: LiteFinance MT5 Demo Hedge; symbol `XAUUSD_o`; server UTC+3.
- Digits/point/tick: 2 / .01 / .01; tick value $1 per lot per tick.
- Contract: 100; min/step lot .01/.01; market execution, Fill or Kill.
- Commission: $5 per lot per deal; virtual round-turn model $10/lot.
- Swaps in points: long -89.136, short +3.45; Wednesday triple.
- Server trade session observed around Mon–Fri 01:06–23:59; rollover boundary server23:55 / UTC20:55.

## Data semantics/freshness
- Raw supplied MT5 export timestamps are broker server UTC+3, not UTC; normalize by subtracting 3h.
- Supplied raw OHLC research extends through roughly 2026-07-21 server time.
- MT5 backfills demonstrate signal calculations through 2026-08-10 but are not August P&L evidence.

## Candidate status
### Triple SR V1.2.2 — active virtual/demo preparation
- Chart-TF HA/TIA EMA52 + HT2/HT4 + movement + TIA extension <=1.5 ATR.
- Quality applies before state gate.
- `.01` account form, SL16, +16 runner activation, +1 lock, delayed 3/4 trail, 72 bars, no same-bar reentry, rollover flat.
- MT5 signal parity: 156/156 exact UTC/direction matches.
- MT5 virtual execution parity: 142/142 entries and exits; all P&Ls within $0.01 after swap update.
- Still not live approved: corrected short holdout WR 44%, TPM 80; four-week observation pending.

### V8 V1.2 — archived branch
- Not created from Triple; only shares common infrastructure.
- Corrected UTC+3/cost/account-form profile fails balanced DD/PF/TPM screen.
- Preserve source/artifacts. Future redesign must be independent, source-exact and predeclared.

## Major historical discoveries
- Legacy MSI/Champion same-hour higher-TF mapping had look-ahead contamination; do not use legacy claims.
- Triple quality gate ordering defect in older Python post-filter trace was corrected after MT5 backfill; Pine/MT5 behavior is canonical V1.2.
- Python virtual runner trail previously allowed impossible stops beyond bar extreme; corrected to cap at extreme ± tick.
- Same-bar reentry was removed in MT5 V1.2.1; calendar-gap swap accrual added V1.2.2.

## Current next phase
1. Build demo-only Triple executor with default `AllowDemoOrders=false`, explicit safety limits and full actual-deal reconciliation.
2. Run it alongside Triple read-only virtual monitor.
3. Deploy read-only real-account shadow tools using a fixed internal $1,000 reference; do not send real orders.
4. Use Smart Journal for immutable events, attribution and quarantined hypotheses.
5. Four-week review: no automatic live promotion.
