# V8 + Triple Pine parity checklist

This checklist gives **both** candidates the same external validation standard. It does not need TradingView paid-data export.

## Preconditions

- Use the broker-compatible XAUUSD chart on **standard candles**, M5.
- Set chart timezone to UTC for the comparison session, or record the chart timezone clearly.
- Do not use Heikin-Ashi/Renko for execution validation.
- Set the strategy assumptions to the documented provisional values only for a visual paper check; they are not verified broker costs.
- Do not change signal/exit inputs while collecting the sample.

## Candidate scripts

| Candidate | Pine script | Python reference |
|---|---|---|
| V8 | `adapters/pine/V8_QuantForge_Paper_Strategy.pine` | `reports/indicator_audits/V8_LIVE_signal_trace.csv` |
| Triple | `adapters/pine/Triple_QuantForge_Paper_Strategy.pine` | `reports/indicator_audits/TRIPLE_chart_tf_signal_trace.csv` |

## Manual alert sample (minimum 20 decision events each)

For each candidate, create the built-in long/short alerts. Record the alert timestamp, side, symbol, chart timeframe and chart timezone in a simple text/CSV note. For each event compare:

1. timestamp normalized to UTC;
2. direction;
3. the next M5 open eligible for simulated entry;
4. whether the input bar was a fully completed candle;
5. V8 only: ADX, CHOP, movement, HT state and clock-block state;
6. Triple only: HT2/HT4 state, TIA direction and movement state.

A single mismatch is a discrepancy to explain—not a parameter to silently tune away. Distinguish a data-feed/candle mismatch from an implementation mismatch.

## Order/exit spot checks (minimum 10 closed trades each)

For each selected trade, record entry time/price, initial stop, Unit-A target, Unit-A outcome, runner stop sequence, exit time/price, and time-stop if any.

Required conservative checks:

- A stop and target touched within one OHLC bar is treated as **stop-first** in QuantForge research.
- A trailing stop tightened from a bar's high/low may not fill retroactively within that same bar.
- An opposite signal while a V8 runner is active must not close/reverse it in the no-churn form.
- Triple MTF source functionality is out of scope. The current adapter is chart-timeframe only.

## Pass threshold and status

- **Signal parity provisionally passes** only if all sampled timestamps and directions match after timezone/feed normalization.
- **Execution parity does not pass** until the broker metadata is known and MT5 demo fills have been reconciled.
- A Pine backtest result that differs from QuantForge’s pessimistic OHLC outcome is documented; it is never used to overwrite the causal canonical ledger.

## What to send back

A screenshot or pasted table is enough:

`candidate, chart_timezone, alert_time, UTC_time, direction, chart_bar_open, notes`

Also provide the MT5 symbol specification when available. Do not share credentials, account numbers, or personal information.
