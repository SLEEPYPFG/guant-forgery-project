# LiteFinance mock integration

## Reused from supplied `live mock` Pine concept
- standard-candle requirement;
- warmup guard;
- explicit spread/slippage assumptions;
- configurable one-bar signal/processing delay;
- multiple balance/risk scenarios;
- visual dashboard concept.

## Corrected for QuantForge
- Source strategy signals replace the mock RSI placeholder.
- Buy/sell fills are modelled with bid/ask cost rather than a Pine limit price alone.
- A signal at completed t-1 is eligible at open t; a delay is a deliberate stress scenario, not a barssince shortcut.
- Each risk model has its own actual order quantities and ledger; balances are not arithmetic rescalings of one strategy.equity path.
- Unit A/Unit B, stops, targets, BE, trailing, time exits and costs are accounted in the execution laboratory.
- Synthetic chart prevention is a source audit rule; no simulation is performed on Heikin-Ashi/Renko prices.

## Initial calibration from supplied LiteFinance MT5 exports
Raw exported spreads show different regimes:
- historical Gold M5 median: 8 points;
- recent XAUUSD M5 median: 22 points;
- supplied Pine mock default: 35 points = 0.35 price units.

The backtest uses scenarios, not one asserted truth:
1. observed-median historical spread;
2. recent-data median spread;
3. Pine mock 35-point baseline;
4. 2x and 3x stress.

The price-point conversion is currently an explicit `.01` assumption because the mock says 35 points = 0.35. Replace it after confirming LiteFinance `SYMBOL_POINT` and tick-value metadata.

## Non-negotiable limitation
A TradingView mock cannot reproduce broker queue position, requotes, stop gaps, partial fills or real news spreads. It is a paper diagnostic only. MT5 demo reconciliation remains required for any live consideration.
