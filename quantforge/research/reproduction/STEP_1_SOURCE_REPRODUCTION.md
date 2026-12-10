# Step 1 — source-reproduction inventory

## Objective
Turn every selected source into a reproducible strategy specification before it
is optimized. A source is never represented by dashboard text alone.

## Reproduction contract
Each source requires:
1. immutable source hash;
2. exact input defaults;
3. signal formula and completed-bar timing;
4. position state and suppression/reversal rules;
5. order lifecycle (stop, target, partial, BE, trail, time exit);
6. cost and contract assumptions;
7. a timestamped Pine or MT5 signal/trade export as final parity oracle.

## Current source status
See `source_registry.json` for the lightweight, hash-based inventory.

### Completed partial reconstructions
- M5 V2 A
- M5 V2 B/C (C is duplicate of B)
- M15A
- M15B Bollinger/EMA
- V8 LIVE/BT entry families
- Triple Merged chart-TF proxy
- CHAMPION corrected component ablation

### Blocking data still required for exact source parity
- TradingView alert/strategy export with timestamps and sides
- MT5/Python bot trade log with entry/exit/lot/partial/exit-reason fields
- LiteFinance symbol contract metadata

## Rule
No exact-reproduction status is assigned until the trade-level export is reconciled.
