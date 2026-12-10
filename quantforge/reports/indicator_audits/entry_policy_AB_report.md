# Entry policy test — M5 V2 A, B and C

## Scope
M5 V2 C is a source duplicate of M5 V2 B and inherits its result. Neither A nor B/C contains a Bollinger Band calculation; this is a generic repeated-signal policy test, not yet a Bollinger-specific test.

The paper broker already enforces the safest default: **one open position at a time**. Signals received while a position is open cannot add another position.

## Results

| Indicator | Policy | Accepted signals | Closed trades | Return | Max DD | WR | PF |
|---|---|---:|---:|---:|---:|---:|---:|
| A | one open position | 3,632 | 553 | -10.85% | 20.03% | 33.1% | 0.94 |
| A | 10-bar cooldown, symmetric opposite exception | 3,632 | 553 | -10.85% | 20.03% | 33.1% | 0.94 |
| A | 20-bar cooldown, symmetric opposite exception | 3,632 | 553 | -10.85% | 20.03% | 33.1% | 0.94 |
| B / C | one open position | 1,045 | 349 | -16.55% | 20.22% | 30.7% | 0.84 |
| B / C | 10-bar cooldown, symmetric opposite exception | 500 | 356 | -16.39% | 20.06% | 30.9% | 0.85 |
| B / C | 20-bar cooldown, symmetric opposite exception | 426 | 331 | -16.55% | 20.22% | 30.8% | 0.83 |

## Decision
- **A:** no effect. Its current one-entry-per-regime state already prevents the relevant repeat entries.
- **B/C:** 10 bars produces a negligible improvement, far below the threshold for a real strategy change; 20 bars is worse. Neither fixes the negative expectancy.
- No cooldown policy converts either indicator into a viable candidate.

## Correct future reversal test
A true opposite-entry test must explicitly model: confirmed opposite signal -> close old trade and charge exit friction -> open reversed trade at the same next-bar open (or delay it one more bar), subject to one total position and full ledger accounting. This must not be confused with stacking a second trade. It will be run against the actual Bollinger indicator when supplied.
