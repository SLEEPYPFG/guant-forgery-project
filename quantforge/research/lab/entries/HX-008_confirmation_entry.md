---
id: HX-008
type: entry_rule
name: "One-bar confirmation entry"
version: "1.0"
parent_ids: ["V1.2.2"]
created: 2026-08-14
status: PROPOSED
code_paths: ["research/indicators/hx008_pullback_confirmation.py"]
params: {confirm_bars: 1}
hypothesis: "Wait for a follow-through close beyond the decision bar before entering; filters fakeouts at the swing."
math: |
  entry = open[j+1] where j is first bar in [i,i+confirm_bars] with close[j] > close[i-1] (long)
  or close[j] < close[i-1] (short), and new high/low made.
results_full_sample: {trades: 419, wr: "52.0%", pf: 1.64, net: 1914.95, dd: 188.48}
results_wf: {folds: 5, mean_pf: 2.75, worst_pf: 1.32, all_positive: true, mean_wr: "58.9%"}
regime:
  works_best_in: ["TREND"]
  works_poorly_in: ["CHOP"]
  trade_count_penalty: "-63% trades filtered"
why_not_promoted: "Higher PF/trade but net $/mo is roughly half of V1.2.2 baseline due to reduced trade count. Good alt profile but not a replacement."
use_cases: ["High-conviction / low-frequency alt profile", "Filter for larger lot size per trade"]
related_entries: ["V1.2.2"]
---
