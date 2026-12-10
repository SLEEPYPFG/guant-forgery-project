# Triple Merged — full candidate protocol expansion

**Purpose:** bring Triple through the same candidate-development lenses already used for V8: causal trace, declared entry-quality ablation, no-churn/reversal-state testing, LiteFinance mock cost stress, non-overlapping holdout, account-specific single-unit form, one-piece Pine adapter, and a parity checklist.

This report is **not** a comparison with V8 and does not choose between strategies.

## Fixed research contract

- Candidate: **chart-timeframe-only** TIA EMA52 + independent HalfTrend 2/4 + movement Triple stream.
- The original MTF branch is excluded. No higher-timeframe claim is made.
- Signal uses completed bar `t-1`; earliest entry is open `t`.
- One total position; stop-first OHLC tie; a newly tightened trail is live only on a subsequent bar.
- Common exit profile: SL16, 20% Unit-A target16, 80% runner, +1 lock, 3/4-point step trail delayed five bars, 72-bar cap.
- New protocol runs use the configurable provisional Classic mock: 35-point spread × `.01`, 3-point slippage × `.01`, zero commission; terminal metadata is still unverified. This explains small differences from older Triple report figures that used a different generic cost object.

## New parity artifacts

| Artifact | Status |
|---|---|
| `adapters/pine/Triple_QuantForge_Paper_Strategy.pine` | One-piece paper strategy already present; static integrity PASS |
| `reports/indicator_audits/TRIPLE_chart_tf_signal_trace.csv` | **New**; 1,363 causal chart-TF signal rows, UTC, source hash and native features |
| `research/reproduction/V8_AND_TRIPLE_PINE_PARITY_CHECKLIST.md` | **New** common external trace/exit validation procedure |
| `TRIPLE_FULL_PROTOCOL.json` | **New** machine-readable protocol output |

## 1. Native entry-quality ablation

The test is intentionally small and declared before interpreting it. It uses Triple’s own TIA extension, candle body and movement attributes—not a borrowed V8 signal rule.

| Filter | Signals | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 1,363 | 19.48% | 5.67% | 50.9% | 1.77 | 72.3 |
| TIA extension <= 1.0 ATR | 730 | 8.96% | 5.39% | 49.1% | 1.60 | 40.7 |
| **TIA extension <= 1.5 ATR** | **963** | **14.91%** | **5.29%** | **51.7%** | **1.81** | **52.6** |
| Body >= 0.25 ATR | 1,140 | 15.00% | 5.44% | 49.6% | 1.68 | 61.2 |
| Extension <=1.5 + body + movement composite | 795 | 10.86% | 4.76% | 49.7% | 1.68 | 43.9 |

**Finding:** the extension <=1.5 ATR filter is a viable *research profile*: it improves PF, WR and frequency while retaining the monthly target in this historical sample. It is not promoted automatically: it was discovered in the same corpus and needs the same frozen forward, Pine and MT5 reconciliation as baseline.

## 2. Position-state / no-churn ablation

| State policy | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|
| **Ignore opposite, 72-bar cap** | **19.48%** | **5.67%** | **50.9%** | **1.77** | 72.3 |
| Ignore opposite, 48-bar cap | 19.02% | 5.72% | 50.9% | 1.76 | 73.6 |
| Exit on opposite, 72-bar cap | 19.48% | 5.77% | 50.4% | 1.77 | 72.5 |
| Queue reversal, 72-bar cap | 19.31% | 7.12% | 50.1% | 1.74 | 73.8 |

**Finding:** retain the same conservative no-churn principle as V8: ignore opposite signals while a position is active. Reversal adds drawdown and does not earn its complexity. The 48-hour/48-bar alternative has not shown an improvement.

## 3. Cost stress

Baseline and the conservative extension-only research profile were retained side by side rather than selecting a hidden best variant. Full figures are in JSON.

- Baseline remains positive through 3x declared mock friction.
- Extension <=1.5 ATR is now explicitly included in the same 1x/2x/3x stress pipeline.
- These are model costs, not a substitute for MT5 spread/tick fills.

## 4. Separate XAUUSD recent holdout

The full historical GOLD M5 source ends before the separately delivered XAUUSD holdout, so the holdout was rebuilt from its own raw source—no nonexistent dataframe slice was used.

| Profile | Trades | Monthly-period net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 174 | 29.42% | 3.18% | 52.3% | 1.83 | **104.8** |
| Extension <=1.5 ATR | 120 | 20.04% | 5.00% | 52.5% | 1.84 | **72.3** |

The extension filter materially improves the balanced-frequency issue on this holdout. This still is only about seven weeks and cannot validate a deployment claim.

## 5. $1,000 Classic single-unit feasibility form

The research 20/80 `.01 + .01` barbell is not feasible under the provisional 2% cap. A one-unit `.01`-equivalent test was therefore run at 1.6% initial stop risk (16 points × 100 oz × .01 / $1,000), pending broker tick/contract confirmation.

| Profile | Monthly net | DD | WR | PF | TPM |
|---|---:|---:|---:|---:|---:|
| Baseline single unit | 51.38% | 10.59% | 50.9% | 1.95 | 72.3 |
| Extension <=1.5 ATR single unit | 38.98% | **8.04%** | — see JSON | **2.00** | **52.6** |

These figures must not be read as expected account growth. They merely establish that the engine can model the actual one-unit sizing constraint instead of rescaling a barbell equity curve. Exact lots/tick value and margin remain pending MT5 metadata.

## Current Triple status

`STRONG_RESEARCH_CANDIDATE — FULL PROTOCOL EXPANDED — NOT PAPER-DEMO ELIGIBLE`

Remaining gates are exactly the same type required of V8:

1. manual TradingView alert timestamps against the internal CSV trace;
2. LiteFinance MT5 symbol point/tick/contract/server-time confirmation;
3. exact MT5 demo trade reconciliation, including exit sequencing;
4. frozen, chronological follow-forward sample; and
5. four calendar weeks of demo observation.

No profile is deployed, no broker order is placed, and no performance result is guaranteed.
