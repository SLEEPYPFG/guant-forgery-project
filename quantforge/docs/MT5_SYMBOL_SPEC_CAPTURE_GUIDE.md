# LiteFinance MT5 XAUUSD_o — symbol specification capture guide

## Why this is needed

The supplied chart screenshot confirms the active broker symbol is `XAUUSD_o` on M5. The exact symbol specification is needed to replace all provisional paper assumptions before creating the broker-demo EA/reconciliation layer.

No credential, account number, deposit history, or personal data is needed.

## Where to find it in MT5

1. Press **Ctrl+M** to open **Market Watch** if it is not visible.
2. In Market Watch, right-click anywhere and choose **Show All** if `XAUUSD_o` is not listed.
3. Find and select **`XAUUSD_o`** exactly—including the `_o` suffix.
4. Right-click it and select **Specification** / **Contract specification**.
5. Take one or more screenshots of the specification dialog. Scroll if needed so every requested field is readable.

Alternative: on the open `XAUUSD_o` chart, right-click and use the symbol/specification item if your MT5 build presents it.

## Fields to capture

Please capture these values exactly as MT5 displays them:

### Price and contract
- Symbol
- Digits
- Point
- Tick size
- Tick value
- Contract size
- Profit currency
- Margin currency

### Trading constraints
- Minimum volume
- Maximum volume
- Volume step
- Stops level
- Freeze level
- Execution mode
- Filling mode / order filling policy

### Margin and financing
- Initial margin, maintenance margin, or margin rate/leverage details shown
- Swap type
- Swap long
- Swap short
- Triple-swap day

### Time
- The server clock shown by MT5 at the time of the screenshot.
- Your local Tehran clock at that same moment, if convenient. This lets us verify server offset.

## What is already observed but still provisional

From the screenshot received:

- Symbol: `XAUUSD_o`
- Chart: M5
- Terminal time bar: 2026-08-07 23:55
- Visible quote: bid 4341.97 / ask 4342.09
- Visible spread at that instant: 0.12 price units
- Display precision appears to be two decimals
- UI volume selection: 0.01

A single quote snapshot is **not** used as the definitive spread/tick/contract calibration.

## After the specification screenshot

QuantForge will:

1. replace point, tick, contract, lot, margin and swap assumptions centrally;
2. recompute actual `.01` stop risk and margin for the $1,000 demo account;
3. produce the closed-bar `XAUUSD_o` M5 EA/core specification;
4. keep the same fixed V1.1 strategy rules—no parameter optimization;
5. prepare the four-week reconciliation log around actual LiteFinance fills.
