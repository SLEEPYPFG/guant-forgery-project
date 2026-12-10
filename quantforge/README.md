# QuantForge Research Lab

A portable, paper-only trading research platform rebuilt from Projects 1–3.

## Design commitments
- **No live order execution.** This project produces analysis, signals, and paper-trade ledgers only.
- **Causal execution:** signal at closed bar *t*; earliest entry at open *t+1*.
- **Conservative OHLC fills:** if stop and target can both be touched in one bar, the stop wins.
- **Explicit costs:** spread, adverse slippage and commission are charged in the ledger.
- **Evidence, not claims:** strategy candidates require a reproducible config hash, data hash and validation report.

## Quick start
```bash
python app.py --demo
python app.py --csv path/to/ohlc.csv --strategy trend
python app.py --serve
```

CSV requires `time,open,high,low,close`; common MT5 `<DATE>,<TIME>,<OPEN>...` exports are accepted.

## Modules
- `core/data.py` – deterministic input normalization and data-quality report
- `core/strategy.py` – causal trend candidate (KAMA + ADX + choppiness + movement)
- `core/engine.py` – event-driven single-position paper broker and full ledger
- `core/risk.py` – position sizing, daily loss, drawdown and risk circuit breakers
- `core/validation.py` – leakage mutation test, costs stress, walk-forward, Monte Carlo
- `core/registry.py` – JSON experiment registry and audit hashes
- `web/` – local dashboard

## Important limitation
This is a research tool, not investment advice or a guarantee of returns. Backtests do not predict future results. Validate on broker-specific demo data before considering any live use.

### Execution laboratory
`core/execution_lab.py` compares exit architectures under an identical causal
signal stream: fixed/ATR/structural stops, targets, partials, BE, step/ATR
trailing, time exits, and controlled reversals. It is paper-only.

### Acceptance governance
All future candidates are evaluated with `core/acceptance.py` and the balanced
post-cost framework in `research/BALANCED_ACCEPTANCE_FRAMEWORK.md`.

### LiteFinance mock profile
`core/litefinance_mock.py` and `research/LITEFINANCE_MOCK_INTEGRATION.md`
translate the supplied TradingView mock assumptions into configurable paper
execution scenarios using observed MT5 spread columns where available.

### One-piece integrity
`core/consistency.py`, `core/pine_integrity_audit.py`, and
`research/ONE_PIECE_STRATEGY_POLICY.md` prevent dashboard/signal/ledger drift.
