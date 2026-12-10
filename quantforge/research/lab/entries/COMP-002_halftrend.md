---
id: COMP-002
type: indicator
name: "HalfTrend dual-direction (fast=2, slow=4)"
version: "1.0"
parent_ids: []
created: 2026-08-12
status: ACCEPTED
code_paths: ["core/triple_v1_2.py"]
params: {fast_amp: 2, slow_amp: 4}
math: |
  Uses rolling high/low over `amp` bars and SMA of those extremes to flip trend direction when
  price closes beyond the swing of the previous direction. Double-alignment (fast AND slow flipped)
  required for entry.
why_it_worked: "Reduces whipsaws vs a single MA crossover; the fast/slow pair behaves like a slow confirmation."
regime: {works_best_in: ["TREND"], works_poorly_in: ["CHOP"], neutral_in: ["MID"]}
use_cases: ["Directional confirmation filter for Triple SR"]
related_entries: ["V1.2.2"]
---
