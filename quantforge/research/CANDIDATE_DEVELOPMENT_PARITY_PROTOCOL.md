# Candidate-development parity protocol — V8 and Triple

## Rule

V8 and Triple are separate research tracks. From this point, a material engine, validation phase, execution model, risk test, data-quality check, Pine implementation feature, trace artifact, or paper-demo requirement introduced for **either** must be assessed for the **other** in the same research cycle.

“Same” means the same *research question and evidence standard*, not mechanically forcing an indicator-specific filter onto an unrelated signal family.

Example: V8’s EMA extension filter is evaluated on Triple as a **TIA-native extension** filter; Triple’s dual-state confluence is evaluated on V8 only if a causally equivalent V8-native state-quality hypothesis exists. Results are reported as `not applicable`, `rejected`, or `retained`; no silent asymmetry.

## Mandatory phase checklist

| Phase | V8 | Triple chart-TF |
|---|---|---|
| Source audit and provenance | Complete | Complete; MTF branch quarantined |
| Completed-bar / next-open causal trace | Complete | Complete (`TRIPLE_chart_tf_signal_trace.csv`) |
| Common pessimistic execution lab | Complete | Complete |
| Fixed / barbell / runner exit ablations | Complete | Complete |
| Trail delay and no-churn state test | Complete | Complete |
| Native entry-quality ablation | Complete | Complete |
| 1x / 2x / 3x LiteFinance mock stress | Complete | Complete |
| Separate raw-source recent holdout | Complete | Complete |
| Locked chronological forward windows | Complete | Complete |
| Gap / full-bar-delay execution sensitivity | Complete | Complete |
| Trade-sequence bootstrap drawdown sensitivity | Complete | Complete |
| $1k Classic single-unit account form | Complete | Complete |
| Static Pine integrity scan | Complete | Complete |
| One-piece Pine paper adapter | Complete | Complete |
| TradingView external alert trace | Pending | Pending |
| Terminal metadata calibration | Pending | Pending |
| MT5 demo ledger reconciliation | Pending | Pending |
| Four-week demo observation | Pending | Pending |

## Gate discipline

- No new V8 or Triple parameter profile becomes “best” just because it wins the full historical data.
- A retained profile must be rerun through declared cost stress, non-overlapping holdout, account feasibility, and external parity before any status upgrade.
- Neither candidate may be combined with the other on the same account until a one-risk-budget chronological selector ledger is tested.
- “Pending” cannot be replaced by historical charts, static dashboard text, or synthetic trade exports.

## Reporting convention

Every future V8 or Triple report must explicitly include:

1. candidate and source branch tested;
2. source data hash and date range;
3. causal timing and execution assumptions;
4. cost model and calibration status;
5. trade count, monthly net, DD, WR, PF and TPM;
6. 1x/2x/3x cost response when the change can affect fills/frequency;
7. holdout and account-feasibility effect;
8. a decision: retained, rejected, pending parity, or not applicable.
