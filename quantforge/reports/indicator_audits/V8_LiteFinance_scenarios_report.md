# V8 quality candidate — LiteFinance-style scenario scan

## Candidate
V8 LIVE entry stream with clock blackout, quality score >=4, EMA20 extension <=1 ATR, 20/80 16/16 barbell, +1 point lock, 5-bar delayed step trail and 0.75% fixed risk.

## LiteFinance paper scenarios
Point-size conversion assumes `.01` because supplied mock stated 35 points = 0.35. Commission is zero only for the supplied Classic-account mock assumption and must be verified.

| Scenario | Spread | Slippage | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|---:|---:|
| Historical M5 median | 0.08 | 0.03 | 12.24% | 9.02% | 47.8% | 1.62 | 67.7 |
| Recent M5 median | 0.22 | 0.03 | 11.72% | 9.40% | 47.5% | 1.59 | 67.8 |
| Pine mock baseline | 0.35 | 0.03 | 11.47% | 9.69% | 47.3% | 1.57 | 67.7 |
| Mock 2x | 0.70 | 0.06 | 10.57% | 10.72% | 46.0% | 1.52 | 67.7 |
| Mock 3x | 1.05 | 0.09 | 9.62% | 12.00% | 45.2% | 1.46 | 67.4 |

## Interpretation
The candidate remains positive through the mock 2x cost condition. It narrowly misses the 10% monthly objective at mock 3x cost, but maintains DD below 15% and PF above 1.4. It still needs holdout/WF/parity tests and does not meet the preferred 52% win-rate target.
