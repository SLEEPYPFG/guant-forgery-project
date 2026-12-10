# V8 account-specific execution forms

## $1,000 LiteFinance Classic constraint
Layer 2 estimated that 0.01 XAUUSD lot with a 16-point stop risks approximately 1.60% before exact symbol verification. Two minimum 0.01 units would risk roughly 3.21%, above the configured 2% cap. Therefore a 20/80 barbell is not suitable on the current $1,000 standard contract.

## Single-unit alternative
The single-runner form has no Unit-A partial. At +16 points, it activates a +1 lock and then a 5-bar delayed step trail on the one remaining unit.

| Form | Risk | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|---:|
| Single fixed SL16/TP16 | 1.6% | 0.79% | 37.38% | 39.8% | 1.02 | 58.1 |
| Single runner activation SL16/TP16 delay5 | 1.6% | 30.68% | 13.35% | 47.3% | 1.72 | 67.7 |
| 20/80 barbell reference | 0.75% | 12.58% | 8.38% | 50.3% | 1.58 | 64.7 |

## Single-unit cost stress

| Cost | Monthly net | DD | WR | PF | TPM |
|---:|---:|---:|---:|---:|---:|
| 1x | 30.74% | 13.36% | 47.3% | 1.72 | 67.7 |
| 2x | 28.82% | 15.03% | 46.0% | 1.66 | 67.7 |
| 3x | 26.71% | 16.92% | 45.2% | 1.60 | 67.4 |

## Interpretation
The result is a **research projection**, not a recommendation to risk 1.6% live. It shows that the runner logic, not necessarily the two-unit split, accounts for much of the historical result. However, 1.6% is already close to the account's allowed risk cap and must pass pure holdout and demo reconciliation before any paper-demo eligibility.
