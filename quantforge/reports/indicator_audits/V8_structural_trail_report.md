# V8 structural-trailing test

## Candidate context
V8 LIVE clock-blackout entries; quality >=4; EMA20 extension <=1 ATR; SL16 / Unit-A TP16 / 20-80 split / 0.75% fixed risk / LiteFinance mock baseline costs.

## Result

| Trail | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|
| Step +3/+4, delay 5 | **11.47%** | **9.69%** | 47.3% | **1.57** | 67.7 |
| ATR 1.5x, delay 5 | 0.18% | 17.83% | 47.2% | 1.01 | 66.5 |
| Structure 3 bars, 0.25 ATR buffer | -0.17% | 21.24% | 47.1% | 0.99 | 67.3 |
| Structure 5 bars, 0.5 ATR buffer | -0.36% | 22.56% | 47.3% | 0.98 | 66.2 |
| Structure 8 bars, 0.5 ATR buffer | -0.85% | 27.74% | 47.2% | 0.95 | 64.0 |

## Conclusion
The structural and ATR trails preserve nearly identical win rate but give back runner profit and increase drawdown. Under this particular signal/exit geometry, the delayed step trail is materially superior. Structural trailing is not promoted.
