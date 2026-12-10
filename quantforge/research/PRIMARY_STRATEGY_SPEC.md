# Primary strategy specification — supplied design

## Objective
Evaluate the combined trend, price-action and barbell order-management system as one causal strategy, then isolate each component through ablation.

## Signal families

### A. Dual HalfTrend trend entry
- Compute two HalfTrend states; supplied amplitude families include `(2,4)` and `(2,2)` with channel-deviation settings.
- Long candidate only if both states are blue/bullish.
- Short candidate only if both states are red/bearish.
- A signal is confirmed only after the candle closes. Entry occurs no earlier than next-bar open.

### B. Trend Indicator A cloud entry
- Long candidate only when a completed candle body is above the bullish/green TIA line **and** above the upper cloud border.
- Short candidate only when a completed candle body is below the bearish/red TIA line **and** below the lower cloud border.
- Higher-timeframe TIA must use the most recent fully completed higher-timeframe observation.

### C. Combined confluence
- Test A and B separately and jointly. The combined mode must not be assumed superior simply because it takes fewer trades.
- Price-action entries are an execution condition, not a reason to use future candle data.

## Barbell order lifecycle
A trade is one direction and one risk budget, split into two linked units:
- **Unit A (scalp):** fixed TP or R-based target.
- **Unit B (runner):** no fixed final target; runs with a validated trailing rule.
- Both units are opened from the same confirmed setup, with total combined risk capped at the configured per-trade risk.
- When Unit A has verifiably filled, Unit B stop moves to entry plus a configurable lock amount (for example +1 point or +1R) on the following executable update.
- Runner trail may be delayed, stepped, fixed-distance, ATR-capped or structural; each will be tested.

## Two intended profiles
1. **Scalp profile:** lower target, shorter hold, higher trade frequency, strict friction sensitivity.
2. **Swing/catch profile:** wider stop/target, runner-weighted allocation, lower frequency, higher exposure to gaps and regime shifts.

## Main risk hypotheses to test
- Choppy-market loss concentration: ADX, CHOP, movement, volatility and session filters independently and in ablation.
- Exit quality: whether losses are caused by entry signal failure, too-tight stop, premature trail, late trend exit or friction.
- R/R geometry: fixed target vs partial/runner versus ATR-capped ranges.
- Barbell allocation: Unit A/B splits such as 20/80, 30/70, 50/50, but only using total-risk-normalized accounting.
- Trailing policies: no retroactive same-bar trail fills; stop-first ties; precise partial-fill accounting.

## Non-negotiable validation
No strategy profile is considered viable unless source-parity, causal signal timing, full trade ledger reconciliation, costs stress, holdout results and parameter stability are all recorded.
