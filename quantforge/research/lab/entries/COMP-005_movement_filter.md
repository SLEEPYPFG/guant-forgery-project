---
id: COMP-005
type: signal_filter
name: "$20 / 10-bar movement minimum"
version: "1.0"
status: ACCEPTED
code_paths: ["core/triple_v1_2.py"]
params: {lookback_bars: 10, min_range_price: 20.0}
why_it_worked: "Suppresses entries in low-volatility chop where TIA bands don't mean anything; this is the primary defense in cold regimes."
related_entries: ["V1.2.2"]
---
