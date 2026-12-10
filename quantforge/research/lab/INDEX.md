# QuantForge Lab Index

| ID | Type | Name | Status | WR | PF | Best Regime | File |
|----|------|------|--------|----|----|-------------|------|
| COMP-001 | indicator | TIA (True Internal Average) cloud envelope | ACCEPTED |  |  | TREND, MID | COMP-001_tia_bands.md |
| COMP-002 | indicator | HalfTrend dual-direction (fast=2, slow=4) | ACCEPTED |  |  | TREND | COMP-002_halftrend.md |
| COMP-003 | exit_rule | Stepped trailing stop (delay=5, trig=$3, step=$4) | ACCEPTED |  |  | TREND | COMP-003_stepped_trailing_stop.md |
| COMP-004 | exit_rule | Fixed structural stop ($16) | ACCEPTED |  |  |  | COMP-004_structural_fixed_stop.md |
| COMP-005 | signal_filter | $20 / 10-bar movement minimum | ACCEPTED |  |  |  | COMP-005_movement_filter.md |
| COMP-006 | exit_rule | 72-bar hard time exit | ACCEPTED |  |  |  | COMP-006_max_hold_time.md |
| COMP-007 | exit_rule | UTC 20:55 forced flat (pre-swap) | ACCEPTED |  |  |  | COMP-007_rollover_flat.md |
| HX-001 | research | Exit-matrix sweep | REJECTED |  |  |  | HX-001_exit_matrix.md |
| HX-008 | entry_rule | One-bar confirmation entry | PROPOSED |  |  | TREND | HX-008_confirmation_entry.md |
| V1.2.2 | strategy | Triple SR V1.2.2 (frozen production baseline) | ACCEPTED | 51.8% | 1.54 | TREND_UP, TREND_DOWN, MID | V1.2.2.md |