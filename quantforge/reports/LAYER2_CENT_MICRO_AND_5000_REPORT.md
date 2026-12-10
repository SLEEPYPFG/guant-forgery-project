# Layer 2 — Cent/Micro simulation and $5,000 account test

## Critical distinction
A **Cent account denomination** (balance displayed in cents) does not by itself change real USD risk. The trade's economic contract size, minimum lot and volume step determine risk. A true Micro account/symbol may use a smaller contract; that must be read from the broker's specification.

The tables use the V8 16-point stop, requested risk 0.75%, 0.01 min/step, 1:500 leverage and reference price $4,500.

## Standard 100 oz contract

| Balance | Single 0.01+ | Single risk | 2-unit risk | Practical decision |
|---:|---:|---:|---:|---|
| $100 | 0.01 | 16.03% | 32.06% | Reject |
| $500 | 0.01 | 3.21% | 6.41% | Reject under 2% cap |
| $1,000 | 0.01 | 1.60% | 3.21% | Single unit only |
| $5,000 | 0.02 | 0.64% | 0.64% (0.01+0.01) | Barbell possible; split distorted 50/50 |
| $10,000 | 0.04 | 0.64% | 0.64% (0.01+0.03) | Intended barbell feasible |

## Hypothetical true Micro contract: 10 oz/lot
**This is illustrative, not claimed LiteFinance XAUUSD specification.**

| Balance | Single minimum risk | Two-unit minimum risk | Practical decision |
|---:|---:|---:|---|
| $100 | 1.60% | 3.21% | Single unit potentially feasible |
| $500 | 0.32% | 0.64% | Barbell feasible, but 0.75% precision limited |
| $1,000 | 0.16% | 0.32% | Barbell feasible |
| $5,000 | 0.06% | 0.06% | Fine granularity available |
| $10,000 | 0.03% | 0.03% | Fine granularity available |

## Rule
Before selecting a Cent/Micro profile, obtain the specific MT5 symbol's `SYMBOL_TRADE_CONTRACT_SIZE`, min volume and volume step. The tuner will then replace this illustrative scenario with broker-exact values.
