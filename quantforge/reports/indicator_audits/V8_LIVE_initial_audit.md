# V8 LIVE Pine indicator — initial audit and first causal test

## What is stronger in this source
Unlike the earlier indicators, V8 has a concrete state model for an entry, Unit-A target event, runner peak/valley, delay and trail state. It is a useful reference for converting visual Pine state into the canonical paper broker.

## First causal entry test
The Pine exit path has no P&L/accounting, so the entry logic was tested with the canonical cost-aware broker rather than its dashboard labels.

| Mode | Signals | Closed trades | Return | Max DD | WR | PF |
|---|---:|---:|---:|---:|---:|---:|
| HT2 + ADX + CHOP + movement, no clock blackout | 3,632 | 547 | -10.31% | 20.06% | 33.1% | 0.94 |
| Same entry logic, clock blackout enabled | 3,328 | 564 | -5.65% | 20.13% | 34.0% | 0.97 |

The clock filter reduces loss but does not establish a profitable edge. It is not a substitute for an economic-calendar news feed.

## Major Pine parity issues
1. **Same-bar barbell simulation:** entry is set to the current bar open after a decision based on previous-bar filters, then current bar high/low are used to model stop/target. This can be causal, but it needs explicit trade accounting and conservative order priority.
2. **Trailing path optimism:** after TP1, the runner peak is updated with the current bar high (or low), the trail is tightened, and the current bar low (or high) is tested against the newly tightened trail. This assumes a favorable high-before-low path. The canonical engine forbids retroactive same-bar trail fills.
3. **No trade accounting:** spread, slippage, unit allocation, TP1, runner, exit price and P&L are not accumulated. It is still an `indicator()`, not a strategy.
4. **Clock filter inconsistency:** on M5, `minute > 55` does not block the 55-minute bar; the stated "last 5 minutes" logic is not fully represented. Clock blackouts also do not map to actual scheduled news.
5. **Filter timing mismatch:** ADX/CHOP use prior-bar values, while `moveRange` includes the current bar. For a strict closed-bar signal this must be normalized to one data cutoff.
6. **Optional LaRSI semantics are unusual:** long permits LaRSI below 0.5 and short permits above 0.5; this may be intended as a mean-reversion gate, but it needs isolated testing.

## Decision
Keep V8 as a **state-machine reference**, not a deployable indicator/strategy. Its entry components are not profitable in the first cost-aware causal test. Its barbell trail logic will be translated, corrected for intrabar ordering, then evaluated separately against fixed-distance and delayed trail variants.
