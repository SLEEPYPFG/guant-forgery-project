# V8 no-churn candidate — locked forward deployment windows

## Method
- Same locked configuration in every period; no parameter retuning.
- Five 3-month chronological deployment windows.
- Five-day signal warmup before each window.
- LiteFinance mock baseline: 0.35 spread, 0.03 adverse slippage, zero commission Classic-account assumption.
- Preliminary window pass: PF >=1.2, monthly net >=5%, DD <=15%.

| Window start | Monthly net | DD | WR | PF | TPM | Preliminary pass |
|---|---:|---:|---:|---:|---:|---|
| 2025-03-01 | 10.67% | 3.91% | 54.1% | 1.69 | 51.8 | Yes |
| 2025-06-01 | 0.47% | 10.71% | 50.4% | 1.04 | 39.5 | No |
| 2025-09-01 | 17.21% | 6.80% | 50.7% | 1.75 | 68.2 | Yes |
| 2025-12-01 | 17.04% | 4.22% | 47.3% | 1.54 | 85.3 | Yes, but TPM high |
| 2026-03-01 | 22.57% | 5.06% | 52.3% | 1.71 | 90.3 | Yes, but TPM high |

## Result
Preliminary pass rate: 4/5 = 80%.

## Interpretation
- The profile is not uniformly profitable: the June 2025 deployment window is near flat with PF 1.04.
- Later high-performing windows exceed the normal 75 TPM cap; this may imply favorable regime dependency and increased execution risk.
- This is a locked-window stability screen, not a full nested walk-forward optimization. It supports continued research but does not authorize paper demo by itself.
