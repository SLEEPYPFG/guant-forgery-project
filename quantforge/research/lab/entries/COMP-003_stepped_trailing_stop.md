---
id: COMP-003
type: exit_rule
name: "Stepped trailing stop (delay=5, trig=$3, step=$4)"
version: "1.0"
parent_ids: []
created: 2026-08-12
status: ACCEPTED
code_paths: ["core/execution_lab.py"]
params: {delay_bars: 5, trigger_price: 3.0, step_price: 4.0, lock_price: 1.0, activation_price: 16.0}
implements: |
  After price reaches +$16, stop moves to entry+$1; after 5 more bars, each +$3 of profit
  ratchets stop up by $4. Stop never moves against position.
why_it_worked: "Locks +$1 early enough to prevent winners becoming losers; stepped trail gives runners room to breathe (doesn't over-tighten)."
regime: {works_best_in: ["TREND"], works_poorly_in: ["CHOP"], neutral_in: ["MID","SPIKE"]}
metrics: {}
related_entries: ["V1.2.2","HX-001"]
---
