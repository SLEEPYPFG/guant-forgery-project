# LiteFinance execution audit sources

- LiteFinance XAUUSD instrument information: https://my.litefinance.org/trading/info?symbol=XAUUSD
  - public listing consulted 2026-08-08: 1:500 leverage, 100 oz lot, 0.01 minimum/step, stated point price and swaps.
- LiteFinance Classic account page: https://www.litefinance.org/trading/account-types/classic/
  - floating spread, no commission, market execution, 0.01 minimum lot stated.
- LiteFinance account comparison: https://www.litefinance.org/trading/account-types/
  - Classic versus ECN conditions and minimum-volume details.
- LiteFinance XAUUSD instrument page: https://www.litefinance.org/trading/trading-instruments/commodities/xauusd/
  - contract size and current swap information.
- TradingView strategy documentation: https://www.tradingview.com/pine-script-docs/concepts/strategies/
  - constant tick-based slippage, market/limit behavior, fill assumptions, partial exits and strategy emulator limitations.
- MetaTrader 5 real-tick release documentation: https://www.metatrader5.com/en/releasenotes/terminal/1325
  - real tick history, variable within-minute spread and tester behavior.
- MQL5 real tick testing guide: https://www.mql5.com/en/articles/2612
  - distinction among open-price, minute OHLC, generated tick and real-tick modes.
