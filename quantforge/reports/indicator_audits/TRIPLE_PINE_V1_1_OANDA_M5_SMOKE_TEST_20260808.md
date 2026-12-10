# Triple SR V1.1 — OANDA M5 external smoke test

## Observed environment

- TradingView OANDA XAUUSD, 5-minute, standard candles.
- Chart display timezone: UTC (user-confirmed).
- Strategy: `QF Triple Single Runner V1.1 — PAPER`.
- Visible tester interval: 2026-07-13 through 2026-08-08.
- Default V1.1 input string visible on chart; no user parameter adjustment reported.

## Results observed from screenshots

| Metric | V1.1 OANDA M5 result |
|---|---:|
| Closed trades | 55 |
| Winners / losers | 31 / 24 |
| Win rate | 56.36% |
| Total net P&L | +$0.34 (+0.03%) |
| Gross profit / loss | $4.10 / $3.75 |
| Profit factor | 1.092 |
| Expected payoff | +$0.01 |
| Max drawdown | $0.63 (0.06%) |
| Average trade bars | 30 |
| Average profit / loss | $0.13 / $0.16 |

## Delta from V1 external smoke test

| Metric | V1 | V1.1 |
|---|---:|---:|
| Trades | 58 | 55 |
| Win rate | 53.45% | 56.36% |
| PF | 0.968 | 1.092 |
| Net P&L | -$0.14 | +$0.34 |
| Max DD | $1.07 | $0.63 |

This directionally confirms that adding the causal one-entry-per-state gate changed Pine behavior. It does not prove that it precisely matches LiteFinance/Python signals or that the candidate is profitable.

## Decision

`PINE_V1_1_COMPILES_AND_RUNS_ON_OANDA_M5_UTC; EXTERNAL_SIGNAL_PARITY_PENDING`

No strategy parameter has been changed in response to the result. The next evidence step is timestamp/direction inspection against the generated V1.1 canonical trace, followed by LiteFinance terminal metadata and broker-demo reconciliation.
