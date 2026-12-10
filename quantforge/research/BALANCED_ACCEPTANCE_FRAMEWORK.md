# QuantForge balanced strategy acceptance framework

## Goal
Target **net 10%+ monthly return on capital after declared trading costs**, while using a balanced profile for win rate, frequency, drawdown, sample quality and robustness.

This is a research target—not a promise. A candidate that reaches it historically must still pass holdout and paper-demo stages.

## Default profile: balanced intraday
Use for the current Gold intraday strategy family unless a strategy is explicitly classified as scalp, trend-runner or swing/catch.

| Dimension | Minimum | Preferred / target | Rationale |
|---|---:|---:|---|
| Win rate | 45% | 52%+ | Allows asymmetric runner systems while rejecting weak low-WR entries. |
| Profit factor | 1.35 | 1.50+ | Gross wins must materially exceed gross losses. |
| Expectancy | +0.15R | +0.25R+ | Avoids high-WR, low-payoff traps. |
| Trades/month | 22 | 35–65; max 75 | Enough observations but not uncontrolled overtrading. |
| Max drawdown | <=15% | <=12% | Keeps a 10% monthly target risk-aware. |
| Net monthly return | >=10% | 10–20%, not maximised blindly | Calculated after costs. |
| Closed trade sample | >=300 | 500+ | Preliminary minimum before paper-demo. |
| Holdout PF | >=1.20 | >=1.30 | Prevents in-sample-only promotion. |
| Holdout net monthly | >=5% | >=10% | Holdout hurdle is intentionally lower but must remain positive. |
| Walk-forward pass rate | >=60% | >=75% | Stability across chronological windows. |
| 2x cost stress | profitable | positive with PF >1 | Normal broker friction can widen. |
| 3x cost stress DD | <=20% | <=15% | Event-risk resilience. |

## Strategy-specific profiles

### Trend runner
- WR minimum 42%, preferred 48%+
- PF minimum 1.40
- expectancy minimum +0.18R
- 18–65 TPM
- max DD 15%

### Scalp
- WR minimum 55%, preferred 60%+
- PF minimum 1.25
- expectancy minimum +0.10R
- 30–90 TPM
- max DD 12%
- must show stronger cost stress because friction consumes a larger share of the move

### Swing/catch
- WR minimum 40%, preferred 45%+
- PF minimum 1.45
- expectancy minimum +0.20R
- 6–30 TPM
- max DD 15%

## Promotion ladder
1. **Research only:** source captured, causal signal stream and ledger work.
2. **Candidate:** meets base PF, expectancy, cost and drawdown conditions.
3. **Paper-demo eligible:** passes every acceptance gate including holdout, sample and walk-forward.
4. **Paper-demo observed:** four weeks of broker-specific data with signal/fill parity.
5. **Review required:** any live-use consideration remains a user decision.

## Policy
- Win rate is never evaluated without PF, expectancy and payoff ratio.
- All metrics use net P&L after documented costs.
- No source dashboard claim substitutes for a recorded trade ledger.
- An indicator profile cannot pass if it is not reproducible under the canonical signal timing rule.
