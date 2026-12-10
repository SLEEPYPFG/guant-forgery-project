# Four-week demo reconciliation plan

## Start conditions
- Use only a verified XAUUSD Classic symbol profile.
- Use one candidate at a time: V8 or Triple, never both on one XAUUSD account.
- Begin at a risk level permitted by the Layer 2 tuner.
- Keep strategy configuration hash fixed for the whole observation window.

## Daily record
Append all signals and actual orders to `demo_reconciliation_template.csv`.

## Weekly gates
- Signal match rate >=95% between canonical trace and MT5/paper signals.
- Actual average spread/slippage must not exceed the declared 2x scenario without a review.
- Actual trade count must remain inside the strategy's expected band.
- Daily/peak drawdown controls remain active.

## Four-week decision
Paper-demo passes only when return, drawdown, trade count, fill difference and parity are all within predefined tolerances. Otherwise classify as execution-sensitive or recalibrate; do not tune parameters live.
