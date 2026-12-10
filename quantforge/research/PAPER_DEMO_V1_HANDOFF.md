# Paper-demo V1 handoff — only external steps required

## What is ready internally

Two account-feasible, one-unit, paper-only Pine strategies were created:

- `adapters/pine/Triple_QuantForge_SingleRunner_V1.pine`
- `adapters/pine/V8_QuantForge_SingleRunner_V1.pine`

Their shared frozen settings are in `config/paper_demo_candidates_v1.json`.

Both use `.01` as a provisional lot, SL16, +16 runner activation, +1 lock, delayed 3/4 step trail, 72-bar cap and no opposite-signal reversal. They do **not** use the infeasible two-unit barbell.

## External task 1 — Pine compile / visual check

Start with **Triple Single Runner V1** on a standard-candle XAUUSD **M5** chart—not M15. Paste it into TradingView Pine Editor, add it to the chart, and leave the default settings unchanged.

Keep normal completed-bar operation: do **not** enable real-time tick recalculation, bar magnifier, or intrabar-fill features for this causal check. A different vendor/feed can be used only as a compile/visual smoke test; it is not a comparable backtest.

If it does not compile, send the exact compiler error text or a screenshot. Do not try to alter the logic to make it compile.

If it compiles, create the two alert conditions and record 20 decisions in UTC using:

`adapters/mt5/TRIPLE_alert_parity_template.csv`

V8 uses the same procedure later or in parallel for parity; only one candidate should run on the one-account demo ledger.

## External task 2 — LiteFinance MT5 symbol metadata

From the XAUUSD symbol specification in the MT5 terminal, copy values into a copy of:

`adapters/mt5/litefinance_symbol_metadata_template.json`

The essential fields are point, digits, tick size/value, contract size, minimum/step volume and server timezone. Do not provide login details, account numbers or credentials.

## What happens after those two inputs

1. QuantForge reconciles Pine timestamps against the canonical trace.
2. The provisional `.01`, point and cost assumptions are replaced with terminal facts.
3. The matching closed-bar MT5 EA/core specification is generated.
4. The frozen four-week demo ledger begins.

No live order execution is part of this handoff.
