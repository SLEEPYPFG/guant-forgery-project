# V8 vs Triple Merged — Equal-weight research dossier

**Date:** 2026-08-08  
**Scope:** the locked, causal **V8 no-churn** profile and the locked, chart-timeframe-only **Triple Merged** profile. This is a comparison of two research candidates on the same XAUUSD M5 corpus, not an instruction to trade either system and not a combined-system backtest.

## 1. Equal evaluation contract

Both candidates are judged under the same non-negotiable rules:

1. A setup is known only after a completed candle; the earliest simulated entry is the next bar open.
2. One net position/risk budget is used by an individual candidate. No hidden stacking, hedge, or simultaneous opposite position is credited.
3. Costs use the provisional LiteFinance Classic mock (100 oz/lot, `.01` assumed point, 35-point paper spread and 3-point slippage); terminal metadata remains unverified.
4. OHLC ambiguity is pessimistic: an existing stop wins when stop and target are both touched in a bar.
5. A new runner trail becomes live only on a subsequent bar; no same-candle retroactive tightening is credited.
6. Historical returns are **net simulated research metrics**, not forecasts. The 10% monthly objective is an acceptance target, never a promise.

**Shared data:** `GOLD m5.txt`, 100,022 valid rows, 2025-01-22 10:35 UTC–2026-06-23 01:10 UTC, source hash `2973d006c0e76a34`; pure non-overlap XAUUSD holdout begins after that date. There are 368 gaps greater than three expected bars. See `data/validated/manifest.json`.

## 2. What is actually being compared

| Dimension | V8 no-churn candidate | Triple chart-TF candidate |
|---|---|---|
| Signal family | HalfTrend 2 + ADX + CHOP + movement + clock blackout approximation | Heikin-Ashi EMA52 TIA proxy + independent HT2/HT4 states + movement |
| Causal entry policy | completed-bar decision, next-open eligibility | completed-bar decision, next-open eligibility |
| Entry quality policy | baseline no-churn candidate; separate EMA-extension quality variant exists but is not substituted here | structural confluence is intrinsic to the stream |
| Position reaction to opposite signal | ignore while active | no reverse; one position only |
| Exit profile locked for comparison | 20/80, SL16, A target16, +1 lock, 3/4 step runner after 5 bars, time 72 | 20/80, SL16, A target16, +1 lock, 3/4 step runner after 5 bars, time 72 |
| Higher timeframe dependency | none | **none in this candidate**; unsafe MTF source branch explicitly excluded |
| Pine artifact | `adapters/pine/V8_QuantForge_Paper_Strategy.pine` | `adapters/pine/Triple_QuantForge_Paper_Strategy.pine` |

The shared exit specification is intentional: it prevents exit engineering from receiving unequal treatment. Where historical reports used a functionally equivalent 20/80 16/16 delayed-step form, the nomenclature is normalized above.

## 3. Source and implementation quality

| Quality control | V8 | Triple |
|---|---|---|
| Original source had real trade ledger | No; visual/strategy state was not a complete, broker-reconciled ledger | No; source was an indicator/visual construct, not a complete ledger |
| Known source risk | same-bar trail optimism; dashboard/visual behavior is not canonical P&L | MTF security/mapping ambiguity; unsafe MTF mode is excluded |
| Rebuilt causal Python signal stream | Yes; 3,328 baseline trace rows | Yes; 1,363 chart-TF signals |
| Pine one-piece paper adapter | **Newly added**; static integrity scan PASS | Existing; static integrity scan PASS |
| External TradingView signal trace matched | Not yet | Not yet |
| MT5 trade ledger reconciled | Not yet | Not yet |

The Pine integrity scan only detects obvious disconnected dashboard/look-ahead patterns. A PASS does **not** establish that TradingView and Python emit the same signals or fills.

## 4. Aggregate performance, same declared cost environment

| Metric | V8 no-churn | Triple chart-TF | Balanced requirement |
|---|---:|---:|---:|
| Closed trades | 1,113 | 1,227 | >=300 |
| Monthly net | **12.58%** | **19.23%** | >=10% |
| Max drawdown | 8.38% | **5.67%** | <=15%, preferred <=12% |
| Win rate | 50.3% | **50.9%** | >=45%, preferred >=52% |
| Profit factor | 1.58 | **1.77** | >=1.35 |
| Trades/month | **64.7** | 71.3 | 22–75, preferred 35–65 |
| Aggregate balanced result | Pass historical screen | Pass historical screen | Research screen only |

**Interpretation:** Triple currently leads V8 on full-sample PF, drawdown, return and win rate. V8 is closer to the preferred activity range. Neither aggregate score authorizes deployment because all decisive external-parity and broker-demo gates are still open.

## 5. Friction and adverse-cost resilience

| Cost multiplier | V8 monthly / DD / PF / WR | Triple monthly / DD / PF / WR |
|---:|---|---|
| 1x | 12.58% / 8.38% / 1.58 / 50.3% | 19.23% / 5.67% / 1.77 / 50.9% |
| 2x | 11.84% / 8.40% / 1.53 / 49.5% | 18.68% / 6.56% / 1.74 / 50.2% |
| 3x | 11.40% / 8.09% / 1.51 / 49.2% | 17.80% / 6.75% / 1.69 / 49.6% |

Both retained positive simulated results at 2x and remained below the 20% 3x-DD ceiling. Triple is stronger on this dataset. This remains conditional on the provisional point/tick/spread calibration; it is not a broker-fill guarantee.

## 6. Pure non-overlap recent holdout

| Metric | V8 | Triple | Gate / concern |
|---|---:|---:|---|
| Period | 2026-06-23–2026-07-21 | 2026-06-23–2026-07-21 | about one month; insufficient alone |
| Closed trades | 74 | 93 | well below 300 full-sample requirement only if considered alone |
| Monthly-period net | 14.41% | 25.90% | >=5% holdout floor passes |
| DD | 4.08% | 3.95% | passes |
| WR | 48.6% | 48.4% | passes 45% floor; below preferred 52% |
| PF | 1.49 | 1.70 | >=1.20 passes |
| TPM | 79.3 | 99.6 | **both exceed 75 maximum** |

The holdout supports continued research, not a claim of robustness. It is short and its activity is too high for the stated balanced target.

## 7. Locked quarterly forward windows

| Start | V8: monthly / DD / WR / PF / TPM | Triple: monthly / DD / WR / PF / TPM |
|---|---|---|
| 2025-03 | 10.67 / 3.91 / 54.1 / 1.69 / 51.8 | 8.75 / 3.99 / 50.7 / 1.57 / 46.3 |
| 2025-06 | 0.47 / 10.71 / 50.4 / 1.04 / 39.5 | 1.22 / 7.03 / 49.1 / 1.24 / 17.3 |
| 2025-09 | 17.21 / 6.80 / 50.7 / 1.75 / 68.2 | 18.70 / 4.76 / 53.4 / 1.76 / 72.9 |
| 2025-12 | 17.04 / 4.22 / 47.3 / 1.54 / 85.3 | 40.45 / 4.18 / 50.9 / 2.03 / 110.7 |
| 2026-03 | 22.57 / 5.06 / 52.3 / 1.71 / 90.3 | 32.18 / 7.40 / 48.7 / 1.68 / 125.9 |
| Preliminary pass rate | **80% (4/5)** | **80% (4/5)** |

Both suffer the same weak June-2025 regime. The later high-return windows have unacceptable frequency under the balanced ceiling. This is evidence of regime sensitivity, not a reason to tune until that one weak period disappears.

## 8. Same-market dependence and why they must not be stacked

A dedicated signal-overlap artifact was generated at `reports/indicator_audits/V8_TRIPLE_signal_overlap.json`.

- V8 baseline signals: **3,328**; Triple signals: **1,363**.
- Exact simultaneous decisions: **152**, all in the same direction; none opposite.
- Exact timestamp overlap understates dependence: **81.55%** of V8 decisions had a Triple decision within ±72 M5 bars (six hours).
- Signed signal correlation when at least one emits is low (0.071), but this sparse-event correlation is not a portfolio-correlation estimate.

**Decision:** no V8+Triple return summation, no independent `.01 + .01` per-strategy sizing, and no “diversification” claim. Both are XAUUSD M5 trend/confluence systems. A future portfolio experiment must run a single chronological ledger, enforce one aggregate stop-risk cap, and resolve simultaneous/nearby decisions before it can be scored.

## 9. $1,000 LiteFinance Classic feasibility

With the currently provisional 100 oz contract and 16-point stop:

- One `.01` lot has modeled stop risk of approximately **1.60%** after adverse fill allowance.
- A `.01 + .01` barbell has approximately **3.21%** modeled stop risk and violates the 2% cap.
- Therefore the barbell form used for comparable research is **not account-feasible on the current $1,000 Classic account**.
- V8 has a tested single-runner variant; its holdout WR/TPM remains outside the balanced target. Triple still needs an equivalent account-specific single-unit test before a candidate can be compared at that balance.

No Cent-account label is treated as lower USD risk unless contract specifications actually change.

## 10. Equal status scorecard

| Gate | V8 | Triple |
|---|---|---|
| Source audited | Pass | Pass (MTF branch quarantined) |
| Causal signal reproduction | Pass internally | Pass internally for chart-TF only |
| Historical balanced screen | Pass | Pass |
| 2x / 3x cost screen | Pass | Pass |
| Short pure holdout PF/monthly screen | Pass | Pass |
| Holdout frequency within balanced ceiling | Fail | Fail |
| Preferred 52% holdout WR | Fail | Fail |
| External Pine trace match | Pending | Pending |
| LiteFinance terminal calibration | Pending | Pending |
| Account-feasible $1k barbell | Fail | Fail |
| Four-week broker-demo reconciliation | Pending | Pending |
| Current classification | Strong research candidate | Strong research candidate; chart-TF only |

## 11. Ranked but not promoted

1. **Triple chart-TF is the leading research candidate** by current PF/DD/return/cost resilience, but it has the larger frequency overshoot and an excluded MTF source branch.
2. **V8 no-churn is the more implementation-mature candidate** because it has a canonical signal trace and an account-specific single-runner investigation, but it is still not externally reconciled.
3. **Neither is paper-demo eligible today.** The absence of verified tick metadata, external Pine trace evidence, a proper account-feasible profile, and a four-week demo ledger blocks promotion.

## 12. Next equal-work sequence (no blind optimization)

1. Compile both new/updated Pine adapters on a standard-candle XAUUSD M5 chart; capture a small manual alert timestamp sample for each. No paid TradingView export is required.
2. Obtain LiteFinance MT5 symbol metadata: point, digits, tick size/value, contract size, min lot, lot step, swaps, and server timezone. Replace the provisional calibration once, centrally.
3. Build a **single-risk-budget** V8-vs-Triple selector ledger. It will choose at most one candidate/position at a time and report rejection/conflict reasons; it will not sum two separate equity curves.
4. Run an account-specific `.01` single-unit feasibility test for Triple under the same assumptions used for V8. Do not rescale aggregate returns instead of simulating actual lot rounding.
5. Freeze one candidate only after parity matches. Then run four calendar weeks of demo reconciliation against MT5 fills, spreads, and time exits.

Artifacts: `research/indicators/compare_v8_triple.py`, `reports/indicator_audits/V8_TRIPLE_signal_overlap.json`, and both Pine paper adapters.
