# Deep strategy diagnostic — Projects 1–3 and supplied Pine indicators

## Executive finding
The largest issue is not a single indicator. It is **strategy-definition divergence**: entries, exits, sizing, data timing and claimed metrics are often implemented in different files or only described in comments/dashboard text. This prevents a trustworthy answer to “which strategy is best?”

## Critical defects to fix before optimization

### P0 — invalidates performance conclusions
1. **Cross-timeframe ambiguity/leakage** in historical MSI/macro/TIA variants. A higher-timeframe feature must be mapped only after that candle closes.
2. **Indicator/strategy mismatch.** Many Pine files are indicators with visual boxes, while the claimed results came from a separate Python or MT5 engine.
3. **Non-equivalent exits.** Generic tests, Pine visual states, and prior backtests used different partial/BE/trail rules.
4. **Intrabar optimism.** Some variants tighten a trail from the current high/low then permit that new trail to fill in the same OHLC bar.
5. **No unified trade ledger.** Many results do not reconcile individual fills, partial quantities, costs and end equity.

### P1 — likely source of instability
1. Same-direction repeated signals and partially independent entry states.
2. Static cost assumptions that do not use the observed spread distribution or broker contract metadata.
3. Timeframe-based return calculations instead of timestamp-based durations.
4. Fixed target geometry presented as alpha through win rate rather than expectancy.
5. Narrow parameter peaks and multiple-testing selection.

## What the current evidence supports
- A robust platform must favor **single-position risk accounting**, next-bar execution, conservative fill ordering and reproducibility.
- Two-unit barbell orders are valid only when the units share one total risk budget and every partial is ledgered.
- The order-management layer deserves separate optimization from entry signals.
- The supplied full confluence scripts have not yet shown a reproducible cost-aware edge in the rebuilt tests.
- Corrected higher-timeframe MSI cannot currently be treated as an established edge.

## Enhanced V1 research candidate
This is a controlled test specification, not a recommended live strategy.

### Signal
- Run three modes separately: `Dual HT`, `TIA cloud`, `Dual HT + TIA`.
- Every condition is assessed only at completed bar t-1.
- Optional H1 features use prior completed H1 values only.
- One open trade across all modes; repeated same-direction arrows are ignored.
- Opposite signal can be tested as: ignore, exit-only, or close-and-reverse at the next executable open.

### Risk
- Start with fixed fractional risk: 0.25%, 0.5%, 0.75%, 1.0% sweep.
- Total Unit-A + Unit-B initial loss at stop must equal the chosen trade risk.
- Hard daily-loss, max-drawdown and broker lot/margin constraints.

### Exit matrix
Evaluate the *same entries* under:
1. Single unit fixed target/stop.
2. 20/80, 30/70 and 50/50 barbell split.
3. Unit-A target at 1R, 1.5R and 2R.
4. Unit-B break-even at 1R / 1.5R.
5. Immediate versus 3/5/7-bar delayed trail.
6. Step trail versus ATR-capped trail.
7. Time stop and confirmed opposite exit.

### Promotion criteria
A profile needs positive return after cost stress, bounded drawdown, adequate samples, stable neighboring parameters, chronological holdout evidence and an exact ledger. A monthly return target alone cannot promote it.

## Immediate implementation priorities
1. Complete canonical fixed-stop/fixed-target/barbell engine.
2. Add proper signal queues and reversal state.
3. Add broker-symbol metadata and spread-point conversion.
4. Create Pine source audit/parity export protocol.
5. Test enhanced candidates on historical and June–July 2026 holdout data.
