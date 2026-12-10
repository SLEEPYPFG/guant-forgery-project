# LiteFinance Classic account — initial project profile

## Declared account facts
- Account type: Classic
- Starting balance: 1,000 USD
- User display timezone: Asia/Tehran (UTC+03:30)
- Canonical project time: UTC
- Instrument: LiteFinance MT5 XAUUSD export

## Time handling
All data is stored/analysed in UTC. User-facing reports can render Tehran time.

A candle observed as **2026-08-07 23:55** means **2026-08-07 20:25 UTC** only if that timestamp is Tehran local time. It must not be assumed to be MT5 server time: brokers often use a separate server timezone. Verify by comparing MT5 Market Watch/server time with UTC, then record the offset and DST behavior.

## Account/lot granularity constraint
Assuming 100 oz/lot and 0.01 minimum/step:
- 0.01 XAUUSD lot is approximately 1 oz.
- A 16 USD stop has about 16 USD price risk for one 0.01-lot unit, before slippage/costs.
- With 1,000 USD equity, one minimum unit risks about 1.6%.
- A two-unit barbell has a 0.02 minimum total volume and about 32 USD initial stop risk, or roughly 3.2% before costs.

Therefore the generic 0.25%–0.75% research risk profiles cannot be traded exactly on this account with a 16-point XAUUSD stop and 0.01 lot step. The implementation must round up to a valid lot and explicitly report actual risk, or select a different account/symbol contract. It must never pretend that 0.75% risk is achievable if minimum volume makes actual risk higher.

## Conservative initial live-paper constraint
Until the exact symbol specification is read from MT5:
- one position only;
- no two-unit barbell if it forces total risk above the approved limit;
- calculate risk from actual rounded volume, not desired percentage;
- reject any entry where margin/free margin or actual risk violates limits;
- use UTC internally and label server-time uncertainty.
