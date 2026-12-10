# QuantForge R&D Lab Journal

**Purpose (POL-07):** Every indicator, rule, order-management variant, filter,
parameter set, and strategy that has ever been tested in QuantForge is
recorded here. Each entry is a standalone YAML record in `entries/` with a
stable ID (HX-NNN or COMP-NNN) plus a rendered markdown page.

The lab is the data source for the future "arsenal" regime-switching bot
that will pick the right component(s) for the live regime.

## Entry schema (YAML frontmatter + markdown)

Every entry file `entries/<ID>.md` begins with:

```yaml
---
id: HX-008          # or COMP-001 for components
type: indicator | signal_filter | exit_rule | entry_rule | money_management | strategy
name: "One-bar confirmation entry"
version: "1.0"
parent_ids: ["V1.2.2", "HX-002"]
created: 2026-08-14
status: ACCEPTED | PROPOSED | OFFLINE_TESTED | HOLDOUT_TESTED | PARITY_TESTED | REJECTED | CAUTION | ARCHIVED
code_paths:
  - "core/xxx.py"
  - "MT5_DELIVERY/xxx.mq5"
params:
  key: value
implements:
  - "Requires close > decision-close + new high before entry"
hypothesis: "Fakeouts at the swing cause immediate stop-outs; waiting for first follow-through bar filters them."
math: |
  entry_bar = first j in [i, i+N] such that close[j] > close[i-1] and high[j] > high[i-1]
  entry_px = open[j+1]
regime:
  works_best_in:   ["TREND_UP", "TREND_DOWN"]
  works_poorly_in: ["CHOP"]     # reduced trade count
  neutral_in:      ["MID", "SPIKE"]
stable_regimes:
  trend_up: { pnl: $X, wr: Y%, pf: Z, trades: N }
  chop:     { pnl: $X, wr: Y%, pf: Z, trades: N }
metrics:
  trades: N
  wr: X%
  pf: X.XX
  net: $XXXX
  max_dd_pct: XX%
  tpm: XX
  top5_trade_share: XX%
  best_month_share: XX%
  worst_streak: N
  stress_double_spread_pf: X.XX
  walk_forward: { folds: 5, mean_pf: X.XX, worst_pf: X.XX, all_positive: true/false }
why_it_worked: "..."
why_it_failed:   "..."  # if REJECTED
use_cases: ["live direction", "filter only", "component for combo"]
forbidden_uses: ["don't run alone in chop", "don't combine with early exit"]
related_entries: ["HX-NNN"]
parity_notes: "..."
---
```

The markdown body after the frontmatter gives narrative: what was tried,
charts/screenshots, raw result links, anecdotes.

## Index

| ID | Type | Name | Status | WR | PF | Best Regime |
|----|------|------|--------|----|----|----|

(Index maintained by `tools/build_lab_index.py`.)

## Status definitions

- **ACCEPTED** — parity-verified in MQ5/Python, promoted to production profile.
- **PARITY_TESTED** — matches across Python/Demo/Real MQ5 within friction tolerance.
- **HOLDOUT_TESTED** — survives out-of-sample holdout.
- **OFFLINE_TESTED** — evaluated on historical data only.
- **PROPOSED** — hypothesis logged, not yet tested.
- **CAUTION** — works in some regimes but dangerous in others; restricted.
- **REJECTED** — failed WF or lookahead/overfit discovered.
- **ARCHIVED** — historically interesting, no longer promoted.

## Directory layout

```
research/lab/
├── README.md                (this file)
├── entries/
│   ├── COMP-001_tia_bands.md
│   ├── COMP-002_halftrend.md
│   ├── COMP-003_stepped_trailing_stop.md
│   ├── HX-001_exit_matrix.md
│   ├── HX-008_confirmation_entry.md
│   ├── V1.2.2.md
│   └── ...
├── combo_recipes.yaml       # pre-built combos with rationale
└── reports/                 # cross-component studies
```
