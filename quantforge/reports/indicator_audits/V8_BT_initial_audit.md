# V8 BT versus V8 LIVE — order-management comparison

## Source comparison
Both scripts share HalfTrend/ADX/CHOP/movement and regime-entry logic. The material configuration differences are:

| Profile | Stop | Unit-A target | Trail delay | Clock/news blackout |
|---|---:|---:|---:|---|
| V8 BT | 24 | 36 | 7 bars | no |
| V8 LIVE | 8 | 8 | 0 bars | yes |

## First controlled paper comparison
Using a common causal V8 entry stream, fixed 0.5% risk from initial equity, 20/80 partial split, spread/slippage/commission and conservative stop-first ties:

| Profile | Trades | Return | Max DD | WR | PF |
|---|---:|---:|---:|---:|---:|
| BT 24/36, delay 7 | 1,108 | +103.24% | 14.15% | 45.8% | 1.40 |
| LIVE 8/8, delay 0 | 3,039 | +175.03% | 12.18% | 48.3% | 1.22 |

## Interpretation
These raw returns are **not promotion evidence**. They still arise from an unverified single indicator/entry lineage, and LIVE has almost 3x the trade count. The useful observation is structural: the wide BT profile has higher PF but lower frequency; the tight LIVE profile has more trades, lower PF and far greater friction sensitivity. Neither reaches the user's requested 55% WR in this causal run.

## Implementation bugs / risks
- The scripts are indicators, not broker-emulator strategies. No realized P&L/quantity ledger is present.
- Pine's trail can be tightened from a current-bar extreme and filled in the same bar, which is optimistic. The comparison prevented that retroactive fill.
- The LIVE clock news filter is only a schedule approximation and its final-five-minute predicate misses the 55-minute M5 bar.
- Current bar movement is mixed with prior-bar ADX/CHOP. Canonical parity needs one closed-bar cutoff.

## Next action
Do not choose BT or LIVE directly. Use them as two order-management hypothesis families in an independent event ledger, then test a middle profile on the later XAUUSD holdout data under actual reported spread distributions.
