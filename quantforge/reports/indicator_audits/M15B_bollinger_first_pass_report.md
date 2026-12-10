# M15B Bollinger + EMA50 — first causal test

## Tested signal logic
- Bollinger Bands (20, 2.0)
- EMA 50 trend direction
- long: price above EMA and near lower band or confirmed upper-band breakout
- short: price below EMA and near upper band or confirmed lower-band breakdown
- ADX >= 15, CHOP < 58, movement >= 9
- M15 Gold data, prior-bar signals and next-bar paper entry

The supplied Pine script is an `indicator()`, not a strategy. Its SL8/TP8, BE, barbell and trail controls are not executed in the source. The first test therefore uses the canonical conservative paper broker rather than accepting static dashboard text.

## Repeated-signal policy results

| Policy | Signals | Closed trades | Return | Max DD | WR | PF |
|---|---:|---:|---:|---:|---:|---:|
| One open position only | 1,759 | 393 | -19.77% | 20.33% | 31.8% | 0.83 |
| 10-bar cooldown, opposite-direction exception | 1,715 | 394 | -19.81% | 20.37% | 31.7% | 0.83 |
| 20-bar cooldown, opposite-direction exception | 1,643 | 386 | -19.56% | 20.12% | 31.6% | 0.83 |

## Decision
Repeated alerts are not the primary cause of loss in this design. The 10- and 20-bar cooldowns remove signals but do not improve expectancy. The source’s own `pos` variable already tries to suppress entries while a visual position is active.

A true opposite-direction reversal test is a different rule: it needs a fully specified close-old/open-new transition at the next executable open, double friction accounting, and a fixed/ATR exit system. It must not be conflated with duplicate entries.

## Source findings
- `// @version=6` is likely not the valid Pine version directive format.
- Entry uses current-bar BB/EMA conditions for visual arrows; this must be shifted for execution.
- The BB strategy combines mean-reversion entries (near lower/upper band) and breakout entries into one condition. These should be separated and evaluated independently because their economics differ.
- SL, TP, BE, runner and trail inputs are unused in trade execution because there is no `strategy.*` order code.
- The script uses an EMA flip as its only actual visual exit state; it does not implement its advertised barbell exits.
