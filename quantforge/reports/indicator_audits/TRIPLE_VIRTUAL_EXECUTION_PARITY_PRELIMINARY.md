# Triple V1.2 virtual-execution parity — preliminary MT5 backfill

## What passed

The user-run read-only MT5 virtual backfill produced a valid lifecycle ledger:

- 156 candidate signals;
- 143 virtual entries and exits;
- 13 active-position rejections;
- 8 rollover-flat exits;
- no broker order sent.

Against the corrected Python V1.2 virtual reference:

- 142 entry timestamps matched;
- all 142 matched entries had identical exit timestamps;
- after correcting an impossible Python step-trail cap, 141/142 matched P&Ls were within $0.01;
- the remaining <=$0.1035 differences are financing/rounding-level differences.

## Defects identified and fixed in source

1. **Python trailing-stop optimism:** the old engine could set a stepped runner stop beyond the observed favorable extreme. It is now capped at `extreme - tick` for long / `extreme + tick` for short, matching the conservative MT5 monitor.
2. **MT5 same-bar re-entry:** the original MT5 virtual backfill could open a new virtual position on the same bar where the prior one closed. Python intentionally does not re-enter until a later bar. A separately versioned V1.2.1 backfill/monitor adds the causal no-same-bar-reentry guard.

## Status

`EXECUTION_PARITY_NEAR_MATCH — V1.2.1 REPLAY REQUIRED — NO DEMO ORDERS`

No live/demo order authorization follows from this preliminary result.
