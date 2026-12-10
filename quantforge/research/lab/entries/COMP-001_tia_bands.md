---
id: COMP-001
type: indicator
name: "TIA (True Internal Average) cloud envelope"
version: "1.0"
parent_ids: []
created: 2026-08-12
status: ACCEPTED
code_paths: ["core/triple_v1_2.py", "core/indicators.py"]
params: {length: 52, max_extension_atr: 1.5}
math: |
  hac  = (O+H+L+C)/4
  hao  = prev hao + (hac_prev - hao_prev)/2
  hah  = max(H, hao, hac)
  hal  = min(L, hao, hac)
  tio  = EMA(hao, 52), tc = EMA(hac, 52), th = EMA(hah, 52), tl = EMA(hal, 52)
  upper band = th, lower band = tl, midline = tc, trigger = tio
why_it_worked: "Combines midline/trigger crossover with upper/lower envelope extremes to identify overextension."
regime: {works_best_in: ["TREND","MID"], works_poorly_in: [], neutral_in: ["CHOP","SPIKE"]}
metrics: {}
use_cases: ["Primary band envelope for Triple SR"]
related_entries: ["V1.2.2","COMP-002"]
---
TIA bands are a smoother Donchian/Keltner hybrid. Entry occurs when body closes beyond the envelope AND HalfTrend is aligned AND the $20 movement filter passes.
