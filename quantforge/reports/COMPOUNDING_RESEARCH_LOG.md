# Compounding Research Log

**Purpose:** Permanent reference for compounding money-management rules. When porting
QuantForge engines to other instruments/timeframes/strategies, apply the math and
gates here before sizing up. Compounding is not a magic setting; it's a geometric
bet-sizing feedback loop that has hard preconditions. Get those wrong and it
amplifies losses; get them right and it is the largest single contributor to CAGR.

_Last updated: 2026-08-17. All numbers measured against XAUUSD M5, V1.2.3 Full Stack,
100,022 bars (2025-01-22 → 2026-06-23), BASE/WORST friction scenarios._

---

## 1. Compounding mechanics (the engine)

Per-trade anti-martingale sizing used by `core/money_management.py`:

```
lots = current_equity × base_risk_pct × tier_mult[tier] / (stop_distance × contract_size)
```

- `current_equity` is recomputed every trade → lots grow after wins, shrink after losses.
- `base_risk_pct = 0.016` (1.6%). Full Stack multipliers: Tier A=2.0× (3.2%), Tier B=0.0× (blocked), Tier C=1.0× (1.6%).
- Position risk in dollars is bounded at the per-trade budget regardless of stop width.
- Min lot floor = 0.01, lot step = 0.01, max lot 2.0 (broker/risk guard).

Quarterly withdrawal (90-day period):
- Period-end P&L measured; if profitable, withdraw 75% of profit to bank, retain 25% in working capital.
- Losses carry forward (no clawback from already-withdrawn funds).
- Period start balance becomes the new base for next period's DD measurement.
- Circuit breaker: halt trading if balance < 80% of initial ($800 from $1,000).

---

## 2. Hard preconditions (fail any of these → DO NOT compound)

A strategy must satisfy ALL of these before compounding is enabled. These are
measured on the **fixed-baseline (non-compounded) backtest** under WORST-case friction.

| Gate | Threshold | V1.2.3 measured (BASE / WORST) |
|---|---|---|
| Profit Factor (WORST) | **≥ 1.35** | 1.47 / 1.38 ✅ |
| Win rate | **≥ 48%** | 51.2% / 49.7% ✅ |
| Achieved R:R (avg win / avg loss) | **≥ 1.3** | 1.73 / 1.65 ✅ |
| Expectancy per trade | **≥ +0.25R** (target +0.35R) | +0.40R / +0.33R ✅ |
| Max single-trade loss (worst) | **≤ 3.5% of equity** | 3.24% (exactly at budget) ✅ |
| Worst 10-trade rolling drawdown | **≤ 18%** | 11.79% ✅ |
| Longest losing streak | **≤ 9 trades** (plan for 10) | 7 observed ✅ |
| Trades per month | **≥ 50** (LoLN convergence within a quarter) | ~59 ✅ |
| Negative-cohort filter (like Tier-B block) | must exist and remove a cohort with negative E | 31 trades blocked, E<0 ✅ |
| Exit distribution | runners from trailing stops must dominate TP hits | trail wins 60% of profitable exits ✅ |
| DD under WORST friction (fixed baseline) | **≤ 15%** | 14.09% ✅ |

**If a strategy fails any gate in WORST friction, compounding must stay off.**
The universal threshold table in `core/universal_framework.py` (Monte Carlo,
200 paths per WR×R:R cell) quantifies the DD/CAGR trade-off: below PF 1.35 the
p95 DD exceeds 25% under compounding, well past the hard cap.

---

## 3. Why compounding works on V1.2.3 Full Stack and not on plain V1.2.2

Measured marginal contributions (BASE, 17 months):

| Stack | Net $ | $/mo comp | DD |
|---|---:|---:|---:|
| V1.2.2 vanilla (fixed, no tiering) | +$3,820 | +$225 | 9.06% |
| + Tier classification + B-block (M02) | +$3,921 | +$231 | 9.0% |
| + Tiered sizing A=2×/C=1× (M03) | +$4,790 | +$282 | 9.1% |
| + Per-trade compounding (M04, no WD) | +$69,280 | +$4,082 | 14.0% |
| + Quarterly 75/25 WD (M05 = Full Stack) | **+$22,403** | **+$1,320** | **12.97%** |
| (+) Banked via WD (cash out of account) | +$14,789 |  |  |
| Full Stack WORST friction | +$13,936 | +$821 | 17.13% |

Key insight: compounding alone (+M04) explodes paper profit to $69k but
leaves 100% of capital in the account; a single bad regime after a hot streak
can erase it. The 75/25 WD intentionally **sacrifices ~$47k of theoretical
paper CAGR** to bank $14.8k in real cash and reset the lot-size base, capping
tail risk. Net result: lower "on-paper" CAGR than pure compound, but higher
**realized cash in the bank per unit of tail risk**, and the CB never trips.

Why vanilla V1.2.2 doesn't benefit: its PF drops to 1.39 in WORST (below the
1.35 comfort floor), and without Tier-B block the losing-cohort drag means
compound sizing amplifies the worst losing streak more than it amplifies
winners. Conservative (A=1.5×/C=0.8×) produces ~$700/mo, underperforming Full
by ~47% because the 2.0× Tier-A sizing is the geometric-kicker leverage —
halving it loses convexity.

---

## 4. Bet-sizing math (the universal framework)

Half-Kelly for V1.2.3 = 11.6% per trade. We use 1.6% base / 3.2% max — that's
~1/7 of half-Kelly, ~1/14 of full Kelly. This ultra-conservative fraction is
required because:
- Binary-outcome Kelly assumes log-normal returns and no fat tails; real
  M5-exit distributions have fat left tails from slippage, gap rollover, and
  news shocks.
- Quarterly WD resets the bankroll, which reduces the effective Kelly fraction.
- The 20% hard DD cap binds tighter than growth-maximizing Kelly.

For future strategies, set base_risk_pct using the universal table (CAGR/DD
frontier), then HALVE it for live. If the resulting $/mo is not worth the
effort, the edge isn't strong enough — don't increase risk to compensate.

---

## 5. Instrument-parameter mapping (retuning for new markets)

Do NOT copy frozen $16 stop / 2.0× sizing to other instruments. Retune per:

1. Stop distance = ~1.5× median M5 ATR over a 3-month calibration window, then
   round to a round number for broker parity. Confirm stop_tie rate ≤ 28%.
2. base_risk_pct chosen so that the dollar stop = (target % of equity), where
   target % is read from the universal table for the measured WR×R:R.
3. Tier sizing: only add 2× multiplier after demonstrating that the
   high-conviction cohort (Tier-A analog) has PF ≥ 1.7 individually.
4. Always apply Tier-B-equivalent blocking first: identify any cohort
   (time-of-day, regime, HTF filter, etc.) with measured negative E, size at 0.
5. Compounding is enabled LAST, after every other component is frozen and
   passes WORST-friction gates.
6. Withdrawal period length: 90 days was tuned for ~59 trades/month (175/quarter).
   For higher-frequency strategies, 30-day works (we tested, it produces similar
   CAGR but more WD events); for lower-frequency swing systems, 180 days.
   Rule of thumb: period = ceil(150 / trades_per_month) days.

---

## 6. When NOT to compound

- Mean-reversion / scalping strategies with capped wins and fat-tailed losses
  (WR ≥ 60% but R:R < 1.0). Anti-martingale amplifies the rare big loser.
- Any strategy without a hard per-trade stop.
- Strategies that have not been tested across ≥2 friction scenarios
  (BASE + WORST). Single-scenario backtests overstate PF.
- During an observed drawdown exceeding 15% — stop compounding and run fixed
  size until 2 consecutive profitable periods.
- When broker lot constraints prevent correct sizing (min_lot too large for
  current equity → forced over-bet). Must have enough capital that min_lot
  corresponds to ≤ 0.5% risk at the lowest compounded balance.

---

## 7. Periodic-WD protocol checklists

Before enabling M04+M05 (compound+WD) on any new engine, verify all:

- [ ] ≥ 6 months of historical data, ≥ 300 trades in fixed baseline
- [ ] PF ≥ 1.35 in WORST friction
- [ ] CB trip price (80% of initial) never hit in 200 Monte Carlo paths
- [ ] p95 period DD under 20%
- [ ] At least one WD event triggered in sample (validates the math fires)
- [ ] Per-trade worst loss ≤ 3.5% of equity at the highest-tier multiplier
- [ ] Friction model includes commission, slippage, spread, triple-swap, not just spread
- [ ] Compounding code path uses `core/money_management.py:run_with_money_manager`, not a hand-rolled reinvestment formula (the existing walker handles period-boundary closes, swap accrual across period ends, and CB correctly)
- [ ] Outputs include period-by-period WD log and period-relative DD (not just lifetime DD)

---

## 8. Empirical reference: quarterly WD chain for V1.2.3 Full Stack BASE

| Q | Start | Pre-WD | Profit | WD (75%) | Retain (25%) | Next start | DD in Q |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | $1,000.00 | $997.14 | −$2.86 | $0 | $0 | $997.14 | 0.3% |
| 2 | $997.14 | $1,037.83 | +$40.69 | $30.51 | $10.17 | $1,007.31 | 4.0% |
| 3 | $1,007.31 | $1,604.15 | +$596.83 | $447.63 | $149.21 | $1,156.52 | 7.5% |
| 4 | $1,156.52 | $2,620.53 | +$1,464.01 | $1,098.01 | $366.00 | $1,522.52 | 9.1% |
| 5 | $1,522.52 | $19,139.09 | +$17,616.56 | $13,212.42 | $4,404.14 | $5,926.67 | 12.3% |
| 6 (running) | $5,926.67 | $8,613.93 | +$2,687.26 | — | — | — | — |

Total banked: **$14,788.57**. Final account balance: **$8,613.93**. Net to investor
(banked + final − initial) = **$22,402.50**. Matches stress-test numbers exactly.

Note: Q5 is the outsized quarter that produces most of the CAGR. Compounding +
WD captures most of it while ensuring that a post-Q5 cold streak can lose at
most $5,926 − $800 = $5,126 from the account, not $19,139 − $800.

---

## 9. Research TODO (for future engines)

- [ ] Document regime-switching meta-layer: trend engine when ER ≥ 0.20, scalper when ER < 0.20 (scalper not yet built; see notes below)
- [ ] Extend Monte Carlo to model partial closes/trailing stops directly (currently binary outcome is slightly conservative — overestimates DD by 1–3pp)
- [ ] Adaptive base_risk_pct: scale base risk down by realized-vol ratio when DD > 10%
- [ ] Re-optimize WD fraction as a function of edge decay (75/25 is set by user policy, not Kelly-optimal; Kelly-optimal for this PF is closer to 60/40)
- [ ] Per-instrument parameter catalog: once XAGUSD, BTC, USOIL are tuned, append stop_value / base_risk_pct / tier_mult rows here
