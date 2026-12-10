# LiteFinance / TradingView live-mock audit

**Scope:** supplied `live mock` Pine strategy, LiteFinance XAUUSD MT5 data exports, broker instrument/account references, TradingView/MT5 simulator limitations.

## Verified baseline facts to configure, not assume
- LiteFinance's public XAUUSD information currently lists 100 oz per lot, 0.01 minimum volume, 0.01 volume step and 1:500 leverage. See source links in `LITEFINANCE_EXECUTION_SOURCES.md`.
- LiteFinance Classic terms state floating spread, no commission and market execution. ECN conditions differ, so commission must remain account-configurable.
- Swaps and quoted spreads are variable/account dependent; do not hard-code a website snapshot as a permanent cost.
- Your MT5 exports contain per-bar `SPREAD`, which is the preferred historical scenario input. The raw number requires the actual point-size/digit metadata for exact price conversion.

## Defects in supplied TradingView mock

| Area | Existing behavior | Problem | QuantForge correction |
|---|---|---|---|
| Signal | RSI placeholder | Does not test your actual strategies | Inject canonical strategy signal stream |
| Latency | 1 bar = 90–140 ms | An M5 bar is 5 minutes, not 100 ms | Use next-bar signal rule plus price/slippage stress; tick test later |
| Entry spread | limit order at synthetic ask | A limit does not simulate a market order filled worse; it can remain unfilled | Market-style adverse bid/ask adjustment in ledger |
| Exit spread | `strategy.close` with comment | Comment does not make fill occur at synthetic bid | Explicit sell/buy exit price in canonical ledger |
| Slippage | fixed `strategy()` ticks plus custom price | Can double count or use wrong tick conversion | One declared cost model per scenario |
| Balances | rescales same `strategy.equity` | 2%/5% models are not independent position simulations | Separate ledger, sizing, margin and lot-step calculation per model |
| Orders | fixed 0.01 lot | Ignores risk sizing/volume step/margin | Lot calculation from stop distance plus broker bounds |
| Lifecycle | RSI close only | No Unit A/B, BE, trail, time stop or loss halts | Execution laboratory order state |
| News | none | Clock alone does not identify releases | Event calendar adapter later; clock blocks only scenario test |
| Swap | none | Relevant for overnight holds | Configurable swap/day based on broker account symbol metadata |
| Failures | none | No rejection, requote, partial fill or network outcome | Rejection/latency stress scenario; real MT5 demo reconciliation |

## Missing data or configuration
1. Account type: Classic, ECN or Cent.
2. Exact XAUUSD symbol name and MT5 `SYMBOL_POINT`, digits, tick size/value.
3. Commission schedule, if ECN.
4. Swap-free status or symbol swap values.
5. Server timezone and daylight-saving behavior.
6. Actual real-tick history for final tight-stop validation.

## Mandatory simulator tiers

### Tier A — fast research
Historical M5 OHLC with next-bar execution, observed spread scenarios, adverse slippage and stop-first ties.

### Tier B — realistic stress
Recent spread distribution, 2x/3x event scenarios, bar gap handling, failed/rejected-entry probability and delay sensitivity.

### Tier C — MT5 validation
MT5 Strategy Tester using LiteFinance data, `Every tick based on real ticks` where available, account settings, variable spread and random/arbitrary delay.

### Tier D — broker paper demo
Four-week forward comparison of canonical predicted trade events with actual MT5 demo fills.

## Decision
The Pine mock remains useful as a **visual paper dashboard**. QuantForge will not use it as the source of accounting truth. The canonical Python ledger is the source of accounting truth until MT5 demo reconciliation is available.
