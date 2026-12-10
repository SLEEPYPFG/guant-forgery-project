# Layer 2 balance feasibility test — V8 16-point profile

## Assumptions
- LiteFinance Classic account; provisional XAUUSD 100 oz/lot, 0.01 min/step, 1:500 leverage.
- Reference price 4,500 USD.
- 16-point stop; requested risk 0.75%; 2% actual-risk cap.
- Cost allowance: 0.03 points adverse slippage and zero commission only as a Classic mock assumption.

| Balance | Structure | Rounded lots | Actual stop risk | Margin | Safe under 2% cap? | Requested 0.75% accurately achievable? |
|---:|---|---|---:|---:|---|---|
| $100 | single | 0.01 | 16.03% | 9.00% | No | No |
| $100 | 2-unit | 0.01 + 0.01 | 32.06% | 18.00% | No | No |
| $500 | single | 0.01 | 3.21% | 1.80% | No | No |
| $500 | 2-unit | 0.01 + 0.01 | 6.41% | 3.60% | No | No |
| $1,000 | single | 0.01 | 1.60% | 0.90% | Yes | No; minimum lot forces higher risk |
| $1,000 | 2-unit | 0.01 + 0.01 | 3.21% | 1.80% | No | No |
| $10,000 | single | 0.04 | 0.64% | 0.36% | Yes | Yes, approximately |
| $10,000 | 20/80 intended | 0.01 + 0.03 | 0.64% | 0.36% | Yes | Yes, approximately |

## Decision
- $100 and $500 standard Classic-account XAUUSD are not compatible with this 16-point profile under a 2% risk cap.
- $1,000 supports one minimum 0.01-lot unit at about 1.6% stop risk, but not a two-unit barbell.
- $10,000 supports the intended risk and barbell allocation.
- A Cent/Micro account or a smaller contract specification is required if lower-balance users need a true barbell with sub-2% risk.
