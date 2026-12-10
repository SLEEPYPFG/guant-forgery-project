# V8 LIVE parity contract

## Canonical timing
1. A signal condition is evaluated from fully completed bar **t-1** only.
2. A valid order is eligible at the open of bar **t**.
3. Higher-timeframe values, if later enabled, are available only after their source candle closes.
4. Every trace row uses UTC timestamp, source hash, direction and feature values.

## Required fields for any external comparison
`time_utc, symbol, timeframe, direction, signal_id, bar_open, adx, chop, movement, halftrend_state, blocked_reason`

## V8 LIVE source state
- HalfTrend amplitude 2
- ADX minimum 15
- CHOP maximum 58
- movement lookback 15 / minimum 9
- cooldown 5
- clock blackout is a paper approximation, not an economic-calendar substitute
- one total position in canonical engine

## Comparison procedure without paid TradingView export
1. Enable TradingView alerts for the Pine `BUY`/`SELL` conditions.
2. Save alert timestamps manually or from notification/email history.
3. Compare them against `V8_LIVE_signal_trace.csv` by UTC time and direction.
4. Any mismatch is investigated before changing the strategy.

## Do not compare
- Pine visual entry price at current close;
- same-bar trailing outcome;
- historical dashboard performance text.
These are not canonical execution fields.
