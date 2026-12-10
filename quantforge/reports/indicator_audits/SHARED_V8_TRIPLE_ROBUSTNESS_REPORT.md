# Shared V8 + Triple robustness suite — supplied MT5 M5 history

## Purpose and guardrail

This is a **symmetric robustness diagnostic**, not a strategy ranking and not a parameter search. The same fixed execution engine and four predeclared tests were applied to both locked quality-gated research forms using the supplied `GOLD m5.txt` dataset (100,022 valid M5 rows; source hash `2973d006c0e76a34`).

- **V8 form:** completed-bar V8 stream, clock-blackout approximation, quality score >=4, EMA20 extension <=1 ATR, no churn / 72-bar runner.
- **Triple form:** chart-timeframe only; TIA extension <=1.5 ATR, no churn / 72-bar runner.
- **Shared execution:** SL16, 20/80 target16 runner, +1 lock, delayed 3/4 step trail, one net position, stop-first OHLC ties, provisional LiteFinance Classic mock costs.
- **No retuning occurred** in the tests below.

## 1. Canonical and execution-delay sensitivity

| Candidate | Signals | Closed trades | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|---:|---:|
| V8 quality-gated canonical | 1,474 | 1,113 | 12.75% | 8.38% | 50.3% | 1.58 | 65.6 |
| V8 — one additional full M5-bar delay | 1,474 | 1,113 | 11.76% | 7.12% | — | 1.53 | 65.6 |
| V8 — entries immediately after data gaps removed | 1,473 | 1,112 | 12.71% | 8.38% | — | 1.58 | 65.5 |
| Triple TIA-extension canonical | 963 | 892 | 14.91% | 5.29% | 51.7% | 1.81 | 52.6 |
| Triple — one additional full M5-bar delay | 963 | 885 | 14.75% | 4.74% | — | 1.79 | 52.1 |
| Triple — entries immediately after data gaps removed | 962 | 891 | 14.83% | 5.29% | — | 1.81 | 52.5 |

### Reading this correctly

- The one-bar test is deliberately severe: it models an extra **five-minute** delay, not real network latency. It answers whether the edge exists only at an exact bar open.
- Both candidates remained positive under that harsh delay. This is useful robustness evidence, but it does not model real-tick fills.
- Removing entries after source gaps had negligible effect. That reduces concern that the dataset’s 368 long gaps alone produced the observed result. It does not make the source gap-free.

## 2. Locked chronological window screen

Five fixed windows were evaluated without changing parameters. The pass rule is deliberately preliminary: monthly net >=5%, PF >=1.20 and DD <=15%. Both forms passed **4/5 (80%)**. The weak June-2025 regime remains in the evidence; no parameter was tuned to erase it.

This is a chronological stability screen, **not** an optimized walk-forward claim: no in-sample re-optimization was performed, so there is no train/test selection advantage to report.

## 3. Trade-sequence bootstrap stress

1,000 deterministic-seed IID resamples of each candidate’s **historical closed-trade P&L** were run. This only measures sensitivity to trade-order concentration. It ignores regime ordering, changing spreads, market paths and broker execution; it is **not a forecast distribution**.

| Candidate | Bootstrap 95th-percentile DD | Bootstrap 99th-percentile DD | 5th-percentile total return | Interpretation |
|---|---:|---:|---:|---|
| V8 quality-gated | 11.33% | see JSON | 159.57% | A worse historical trade ordering raises DD above the observed 8.38%, still below the 15% research ceiling in this simplified resample. |
| Triple extension-quality | 10.19% | see JSON | 187.52% | Same trade-order sensitivity lens; do not interpret resampled return as likely future growth. |

The complete reproducible output—including all window figures and the 99th-percentile DD—is in `SHARED_V8_TRIPLE_ROBUSTNESS.json`.

## Status after this data-only phase

Both candidates have now undergone the same:

- causal signal reconstruction;
- native entry-quality testing;
- common execution/exit engine tests;
- no-churn state testing;
- 1x/2x/3x modeled friction testing;
- historical gap sensitivity;
- full-bar entry delay sensitivity;
- locked chronological windows;
- bootstrap sequence sensitivity;
- separate recent raw-source holdout;
- $1k one-unit feasibility analysis;
- Pine paper adapter + static integrity scan;
- canonical trace and demo-evidence harness.

The remaining blockers are external, not a lack of supplied historical data: broker symbol metadata, Pine timestamp parity and four-week demo reconciliation. The project will not invent those observations from a backtest.
