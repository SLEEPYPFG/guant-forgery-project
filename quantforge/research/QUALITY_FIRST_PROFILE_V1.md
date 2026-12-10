# Quality-first strategy profile V1

## Purpose
Improve **entry quality and exit efficiency** without assuming that a longer cooldown creates an edge.

## Entry quality: testable, causal score
All features are evaluated on the completed signal bar, then shifted to next-bar execution.

| Feature | Why it is tested | Score contribution |
|---|---|---:|
| ADX quality | Distinguishes minimum trend strength from stronger directional movement | 0–2 |
| Choppiness | Penalizes range-bound conditions | 0–1 |
| Movement relative to ATR | Avoids absolute-point thresholds that fail across volatility regimes | 0–1 |
| Candle-body quality relative to ATR | Separates real directional bodies from wick/noise bars | 0–1 |

Candidate thresholds: score >=2, >=3, >=4. They will be compared against no-quality-score baseline with matched cost and trade frequency.

## Signal modes to evaluate independently
1. HalfTrend regime state.
2. TIA cloud trend state.
3. Dual HalfTrend / TIA confluence.
4. Optional corrected H1 filter only after explicit completed-H1 parity.

## Exit efficiency profiles
The same accepted entries will be evaluated under the following exit models:

### E0 — control
Fixed stop and target; no partials.

### E1 — protective runner
- Unit A target at 1R or 1.5R.
- Unit B remains open.
- Break-even/lock only becomes active from the following candle.
- Trail starts after a 3/5/7 bar delay.

### E2 — structural runner
- Unit B stop is the latest confirmed adverse swing plus an ATR buffer.
- If no valid structure is available, use ATR-capped fallback.

### E3 — stalled-trade exit
- Exit if no defined minimum MFE is reached after N bars.
- Test N=12, 24, 48 depending on timeframe.

### E4 — confirmed trend failure
- Exit only on a completed opposite regime signal.
- Optional close-and-reverse is separate and cannot stack risk.

## Selection criterion
No profile is selected by return alone. It must improve either:
- cost-adjusted expectancy, or
- drawdown-adjusted return,
without failing the balanced acceptance profile:
- balanced intraday WR >=45%, preferred 52%+;
- PF >=1.35;
- monthly net target >=10%;
- DD <=15%;
- 22–75 TPM; and
- holdout/cost-stress/walk-forward gates.

## Anti-overfitting constraint
At most one entry-quality threshold and one exit profile may be promoted at once. Any additional improvement must be tested as a fresh ablation against the locked promoted baseline.
