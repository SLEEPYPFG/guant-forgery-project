# QuantForge Consolidation Architecture

## Purpose
Rebuild the three supplied projects as one portable research, backtest, paper-trading and strategy-audit platform. The source projects are retained as research provenance; their modules are not copied wholesale because they contain duplicate implementations, hard-coded paths, stale research claims, inconsistent accounting, and known MSI look-ahead contamination.

## Source corpus assessed

### Project 1 — OMNI-QUANT foundation
**Retained concepts**
- OHLC normalization and MT5 import handling
- signal parity rule: calculate at close *t*, execute no earlier than open *t+1*
- ATR sizing, drawdown/daily/weekly risk controls
- order-management features: partial exits, time stops, structural trailing, loss attribution
- research registry and revision governance

**Superseded / repaired**
- placeholder web research
- synthetic or assumed metrics in test layers
- simplistic correlation allocation
- hard-coded workspace paths and unsafe log cleanup

### Project 2 — audit and Pine guard extension
**Retained concepts**
- source-level Pine timing / MTF / repaint audit
- friction checks and diagnostic guard requirements
- strategy audit report format

**Superseded / repaired**
- regex-only Pine security parser as a decisive audit
- fabricated trades in 5/9-layer outputs
- unit-mismatched friction-adjusted PF and trade Sharpe calculations
- non-compiling / placeholder Pine guard template

### Project 3 — execution research and forensic history
**Retained concepts**
- instrumented ledger / BDIE test-quality philosophy
- pessimistic intrabar tie-breaker
- research experiment archive, candidate stress tests and negative-result history
- portfolio exposure, margin, circuit-breaker and live-operations requirements
- robust warning record on cross-timeframe MSI leakage

**Superseded / repaired**
- all same-hour-H1 MSI performance lineage
- unverified “champion/certified” labels
- hard-coded and nonportable dependencies
- reports with impossible growth, invalid TPM normalization, or post-insolvency trading
- autonomous live execution instructions

## Canonical architecture

```text
quantforge/
├── core/
│   ├── data.py           data normalization, quality and immutable hashes
│   ├── strategy.py       causal indicator adapters and canonical signals
│   ├── engine.py         event-driven paper broker and trade/event ledger
│   ├── risk.py           position sizing, margin-aware limits, circuit breakers
│   ├── validation.py     causal mutation, costs, walk-forward, Monte Carlo
│   ├── registry.py       experiment provenance and status registry
│   └── [next] indicators.py, portfolio.py, pine_audit.py
├── adapters/
│   ├── pine/             Pine import, audit and parity specifications
│   └── mt5/              demo-log reconciliation only; no order sending by default
├── research/
│   ├── candidates/       configurations tested against a locked baseline
│   ├── rejected/         negative results and invalidated claims
│   └── sources/          citations and evidence quality
├── data/
│   ├── raw/              immutable source imports
│   └── validated/        normalized files + manifest
├── reports/              reproducible experiment records
├── web/                  local dashboard
└── docs/                 portable setup, risk and decision documentation
```

## Mandatory candidate promotion gates
A candidate can only move from `research` to `paper_demo` when all are recorded:
1. Input data hash, symbol metadata, timezone, contract and cost assumptions.
2. Causal signal test passes; no future data changes completed historic outputs.
3. Full trade/event ledger reconciles to final equity and closes/marks the final position explicitly.
4. Stop-first ambiguity model and cost stress results are available.
5. At least one genuinely held-out chronological evaluation; later, rolling walk-forward windows.
6. Parameter-neighborhood and multiple-testing evidence is recorded.
7. Independent implementation/parity review before Pine or MT5 paper adapters are generated.

## “Self-intelligent” operating model
The system may automatically inspect data, flag degradation, score candidates, identify anomalous fills, and propose controlled experiments. It may **not** autonomously alter an approved strategy or execute broker orders. Every proposed strategy revision carries a config diff, evidence, risk impact and approval state.

## Roadmap
1. **Foundation — complete:** portable causal backtest shell, dashboard and provenance registry.
2. **Indicator intake:** ingest each supplied Pine indicator; source audit, parameter extraction, Python parity adapter and isolated evaluation.
3. **Research matrix:** compare each indicator against the locked baseline, including ablation, cost stress, regime and stability reports.
4. **Portfolio/risk:** add broker-symbol metadata, margin/lot granularity, correlations and portfolio exposure controls.
5. **Paper adapters:** generate verified Pine paper/mock view and MT5 log-reconciliation adapter.
6. **Packaging:** create the final documented archive with engines, reports, source manifests and user-supplied data.
