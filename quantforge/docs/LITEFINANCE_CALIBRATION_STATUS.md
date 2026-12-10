# LiteFinance XAUUSD calibration status

## Completed
- Classic account selected.
- 1:500 / 100 oz / 0.01 volume assumptions recorded from public broker information.
- Historic MT5 exports supply observed spread regimes: M5 median 8 points; recent M5 median 22 points.
- Paper mock 35-point scenario, plus 2x/3x stress, are active in the execution laboratory.

## Required terminal verification
The final calibration cannot be declared exact until the connected MT5 terminal supplies the symbol point, digits, tick size, tick value, contract size, volume min/step, swaps and server timezone. The JSON profile deliberately marks these fields provisional.

## Rule
Until verification, reported results are `LiteFinance-style simulation`, not broker-exact backtests.
