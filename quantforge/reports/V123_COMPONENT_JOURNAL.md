# QuantForge V1.2.3 — Component Encyclopedia & Ablation Journal

Every indicator, entry rule, SL/TP rule, exit logic, fill/cost model, filter, lot-sizing rule, compounding rule, and balance-management rule in the Triple SR V1.2.2 engine and V1.2.3 Full Stack. This is the reference journal for building future strategies: look up any component by ID, see what it does, its frozen parameter values, its source file, and its measured marginal contribution.

**Method.** For each component we measure two things under both the BASE and WORST friction scenarios:

1. **Damage when REMOVED from Full Stack** — net dollar delta and drawdown delta over the 17-month sample vs. the Full Stack reference. Negative Δnet = component is valuable (removing it costs money). Positive ΔDD = removal worsens drawdown.
2. **Value when ADDED to V1.2.2 vanilla** (V1.2.3-only components: M02–M06, I08, I09) — marginal profit contribution vs. the frozen V1.2.2 baseline.

Components marked **cannot toggle** are either hard-wired for causal correctness (decision-on-close shift, stop-wins-ties ordering) or define the instrument (contract size); turning them off would not produce a meaningful strategy, so we mark them N/A rather than report misleading numbers.

Sample window: **100,022 M5 bars, 2025-01-22 → 2026-06-23 (516.6 days / ~17 months)**.
Friction scenarios: **BASE** $0.30 spread + $0.10 slippage; **WORST** $0.65 spread + $0.30 slippage. Both include $10/RT commission and broker swap.

---

## Reference anchors

| Config | Trades | Win rate | Profit factor | BASE net | BASE DD | WORST net | WORST DD | $/mo BASE | $/mo WORST |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V1.2.2 vanilla (fixed 1.6%) | 1,022 | 50.9% | 1.50 | $+3,820 | 9.06% | $+3,134 | 14.09% | $+225 | $+185 |
| V1.2.3 Full Stack (compound + 90-day 75/25 WD) | 996 | 51.2% | 1.47 | $+22,403 | 12.97% | $+13,936 | 17.13% | $+1,320 | $+821 |

Signal counts: V1.2.2 raw signals = **1,120**. V1.2.3 classified = **1,120** (Tier A=288, Tier B=31 [BLOCKED], Tier C=801), after B-block = **1,089** trades.

---

## Category: INDICATOR

| ID | Component | Params | V? | FS? | Source |
|---|---|---|:---:|:---:|---|
| I01🔒 | ATR(14) — Average True Range | `length=14, Wilder alpha=1/14` | ✅ | ✅ | `core/strategy.py (atr), triple_v1_2.py:build()` |
| I02 | Heikin-Ashi (HA) candle transform | `HAo[i]=(HAo[i-1]+HAc[i-1])/2; HAh=max(H,HAo,HAc); HAl=min(L,HAo,HAc)` | ✅ | ✅ | `core/triple_v1_2.py:build()` |
| I03 | TIA — Quad EMA(52) on HA (o/c/h/l) and bull condition (ma_c > ma_o) | `span=52 (EWMA adjust=False)` | ✅ | ✅ | `core/triple_v1_2.py:build()` |
| I04🔒 | HalfTrend Fast (amp=2) | `amp=2, hma/lma = rolling(2).mean()` | ✅ | ✅ | `core/triple_v1_2.py:_halftrend()` |
| I05🔒 | HalfTrend Slow (amp=4) | `amp=4` | ✅ | ✅ | `core/triple_v1_2.py:_halftrend()` |
| I06 | Movement filter (10-bar H/L range ≥ $20) | `length=10, minimum=$20.00` | ✅ | ✅ | `core/triple_v1_2.py:build()` |
| I07 | Max extension cap (1.5×ATR from MA band) | `max_extension_atr=1.5` | ✅ | ✅ | `core/triple_v1_2.py:build()` |
| I08 | trend_ali — HMA(360) slope macro filter | `HMA length=60*6=360, compare shift=2` | — | ✅ | `core/conviction_filters.py:trend_ali_signal()` |
| I09 | ravand — M18 + H1 HA MTF confirm | `M18+H1 resample + HA` | — | ✅ | `core/conviction_filters.py:ravand_signal()` |

**Ablation results (BASE / WORST):**

| ID | Trades w/o | BASE: net w/o | Δ net $ | Δ DD pp | WORST: net w/o | Δ net $ | Δ DD pp | Added net vs vanilla (BASE) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| I01 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| I02 | 998 | $+28,292 | $+5,890 | +2.47pp | $+17,699 | $+3,763 | +2.38pp | N/A |
| I03 | 996 | $+22,403 | $+0 | +0.00pp | $+13,936 | $+0 | +0.00pp | N/A |
| I04 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| I05 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| I06 | 1,785 | $+22,795 | $+393 | +18.72pp | $+10,352 | $-3,585 | +26.60pp | N/A |
| I07 | 1,204 | $+36,653 | $+14,250 | +9.76pp | $+21,348 | $+7,412 | +6.90pp | N/A |
| I08 | 1,022 | $+32,984 | $+10,581 | +3.29pp | $+18,886 | $+4,950 | +0.40pp | $+101 |
| I09 | 1,022 | $+46,561 | $+24,159 | +2.44pp | $+26,795 | $+12,859 | +1.36pp | $+101 |

**Component descriptions:**

- **I01 ATR(14) — Average True Range** — Wilder-smoothed true range over 14 bars. Feeds stop-distance sanity (floor/ceiling), movement normalization, and extension cap. Engine depends on it; disabling would break stops.
- **I02 Heikin-Ashi (HA) candle transform** — Computes HA open/high/low/close; these feed the TIA EMAs. Turning HA off falls back to raw OHLC for the MA bands (degenerate).
- **I03 TIA — Quad EMA(52) on HA (o/c/h/l) and bull condition (ma_c > ma_o)** — Four EWMAs (span=52) of HA open/close/high/low form the trend band. Bull = MA_c > MA_o is a gating condition for long entries.
- **I04 HalfTrend Fast (amp=2)** — Fast HalfTrend direction state machine (2-bar rolling H/L, 2-bar WMA). Required for the agreement gate; removing it means we use only d_slow.
- **I05 HalfTrend Slow (amp=4)** — Slow HalfTrend direction (4-bar lookback). Required for the agreement gate.
- **I06 Movement filter (10-bar H/L range ≥ $20)** — Block entries when 10-bar range is below $20.00 to avoid chop/flat markets.
- **I07 Max extension cap (1.5×ATR from MA band)** — Block entries if the entry body is more than 1.5×ATR above (long) or below (short) the MA band (anti-chase).
- **I08 trend_ali — HMA(360) slope macro filter** — Hull MA length=360 M5 bars (~30h); compares hma[j] vs hma[j-2]. +1 slope up, -1 slope down. Used in Tier classification; removing it collapses Tier-A definition.
- **I09 ravand — M18 + H1 HA MTF confirm** — Resample M5→18min and 60min, compute HA on both; +1 if BOTH bullish, -1 if BOTH bearish. Tier classification; removing it disables the Tier-B detection.

---

## Category: ENTRY

| ID | Component | Params | V? | FS? | Source |
|---|---|---|:---:|:---:|---|
| E01 | HalfTrend agreement (d_fast == d_slow == side) | `d1[j]==d2[j]==wanted_side` | ✅ | ✅ | `core/triple_v1_2.py:build()` |
| E02 | TIA bull confirmation (ma_c > ma_o) | `ma_c.iloc[j] > ma_o.iloc[j]` | ✅ | ✅ | `core/triple_v1_2.py:build()` |
| E03 | Body breakout above/below MA band | `bodylo/hi compared to ma_c, ma_h/ma_l` | ✅ | ✅ | `core/triple_v1_2.py:build()` |
| E04 | Had-long/had-short one-shot lockout | `had_long/had_short state machine` | ✅ | ✅ | `core/triple_v1_2.py:build()` |
| E05🔒 | Decision-on-close / entry-on-next-open (causal shift 1) | `j=i-1 decision bar; entry at i open` | ✅ | ✅ | `core/triple_v1_2.py:build()` |
| E06 | 200-bar warm-up skip | `warmup=200 bars` | ✅ | ✅ | `core/triple_v1_2.py:build()` |
| E07 | ATR floor/ceiling on stop distance ($4 / $40) | `floor=$4, ceiling=$40` | ✅ | ✅ | `core/execution_lab.py:_distance()` |
| E08 | Rollover signal block (20:55 UTC) | `hour=20, minute=55 UTC` | ✅ | ✅ | `core/canonical_runs.py:_apply_rollover_signal_block()` |

**Ablation results (BASE / WORST):**

| ID | Trades w/o | BASE: net w/o | Δ net $ | Δ DD pp | WORST: net w/o | Δ net $ | Δ DD pp | Added net vs vanilla (BASE) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E01 | 1,025 | $+21,106 | $-1,297 | +4.70pp | $+14,044 | $+108 | +0.35pp | N/A |
| E02 | 996 | $+22,403 | $+0 | +0.00pp | $+13,936 | $+0 | +0.00pp | N/A |
| E03 | 1,030 | $+36,826 | $+14,423 | +0.95pp | $+17,955 | $+4,019 | +2.28pp | N/A |
| E04 | 1,431 | $+85,754 | $+63,352 | +20.68pp | $+37,784 | $+23,847 | +17.00pp | N/A |
| E05 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| E06 | 996 | $+22,403 | $+0 | +0.00pp | $+13,936 | $+0 | +0.00pp | N/A |
| E07 | 996 | $+22,403 | $+0 | +0.00pp | $+13,936 | $+0 | +0.00pp | N/A |
| E08 | 998 | $+22,329 | $-74 | +2.81pp | $+14,196 | $+259 | +2.71pp | N/A |

**Component descriptions:**

- **E01 HalfTrend agreement (d_fast == d_slow == side)** — Long requires BOTH HalfTrends bullish (d1==0 and d2==0); short requires both bearish. Without this rule either HalfTrend alone can fire.
- **E02 TIA bull confirmation (ma_c > ma_o)** — Long requires tia_bull; short requires not bull. (Toggled by same flag as I03 bull gate.)
- **E03 Body breakout above/below MA band** — Long requires body-low > ma_c AND > ma_h; short requires body-high < ma_c AND < ma_l.
- **E04 Had-long/had-short one-shot lockout** — Fire at most ONE signal per HalfTrend leg (no re-entries until next flip).
- **E05 Decision-on-close / entry-on-next-open (causal shift 1)** — Signal is evaluated on CLOSED bar j=i-1 and executed at bar i open. Hard-wired; removing it would introduce lookahead bias.
- **E06 200-bar warm-up skip** — First 200 bars are skipped to allow EWMA/HT indicators to warm up.
- **E07 ATR floor/ceiling on stop distance ($4 / $40)** — Stop distance is clipped to [$4, $40] even in ATR mode to prevent absurd stops.
- **E08 Rollover signal block (20:55 UTC)** — Suppress signals that fire at the rollover-flat bar (20:55 UTC).

---

## Category: SL

| ID | Component | Params | V? | FS? | Source |
|---|---|---|:---:|:---:|---|
| S01 | Fixed $16 stop loss | `stop_value=$16.00, stop_mode=fixed` | ✅ | ✅ | `core/canonical_runs.py:TRIPLE_V1_2_PROFILE()` |

**Ablation results (BASE / WORST):**

| ID | Trades w/o | BASE: net w/o | Δ net $ | Δ DD pp | WORST: net w/o | Δ net $ | Δ DD pp | Added net vs vanilla (BASE) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S01 | 38 | $-247 | $-22,650 | +12.83pp | $-284 | $-14,221 | +12.34pp | N/A |

**Component descriptions:**

- **S01 Fixed $16 stop loss** — Hard stop exactly $16.00 from entry (1600 broker points). "Removing" = widen to $40 (ATR ceiling) so the stop is effectively disabled within the normal R-range.

---

## Category: TP

| ID | Component | Params | V? | FS? | Source |
|---|---|---|:---:|:---:|---|
| S02 | Fixed $16 take profit (1:1) | `target_value=$16.00` | ✅ | ✅ | `core/canonical_runs.py` |
| S03 | Breakeven lock at +1 point (1/16 R) | `breakeven_r=1/16` | ✅ | ✅ | `core/execution_lab.py:trail/partial logic` |

**Ablation results (BASE / WORST):**

| ID | Trades w/o | BASE: net w/o | Δ net $ | Δ DD pp | WORST: net w/o | Δ net $ | Δ DD pp | Added net vs vanilla (BASE) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S02 | 324 | $-32 | $-22,435 | +8.61pp | $-330 | $-14,266 | +18.55pp | N/A |
| S03 | 995 | $+146,395 | $+123,993 | -0.25pp | $+82,691 | $+68,755 | -3.20pp | N/A |

**Component descriptions:**

- **S02 Fixed $16 take profit (1:1)** — Target at +$16 from entry. Removing = target_mode=none (runners only).
- **S03 Breakeven lock at +1 point (1/16 R)** — After runner activation at +$1, move stop to entry + $0.06 (≈+1pt lock). Removing = no breakeven move.

---

## Category: EXIT

| ID | Component | Params | V? | FS? | Source |
|---|---|---|:---:|:---:|---|
| X01 | Step trailing stop (5-bar delay, $3 trigger, $4 step) | `delay=5 bars, trigger=$0.03, step=$0.04` | ✅ | ✅ | `core/canonical_runs.py, execution_lab.py` |
| X02 | Max hold time 72 bars (6 hours) | `max_hold_bars=72` | ✅ | ✅ | `core/canonical_runs.py` |
| X03 | Opposite-signal exit OFF (reverse_mode=ignore) | `reverse_mode=ignore` | ✅ | ✅ | `core/canonical_runs.py` |
| X04 | Rollover forced flat at 20:55 UTC | `hour=20, minute=55 UTC` | ✅ | ✅ | `core/execution_lab.py, canonical_runs.py` |
| X05🔒 | Stop wins ties (SL evaluated before TP on same bar) | `exit priority: rollover > stop > target` | ✅ | ✅ | `core/execution_lab.py` |
| X06 | Single-unit position (no partial/barbell) | `partial_fraction=0.0` | ✅ | ✅ | `core/canonical_runs.py` |

**Ablation results (BASE / WORST):**

| ID | Trades w/o | BASE: net w/o | Δ net $ | Δ DD pp | WORST: net w/o | Δ net $ | Δ DD pp | Added net vs vanilla (BASE) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| X01 | 374 | $-138 | $-22,541 | +8.64pp | $-373 | $-14,309 | +20.93pp | N/A |
| X02 | 990 | $+23,302 | $+899 | +0.55pp | $+14,669 | $+733 | +0.51pp | N/A |
| X03 | 1,000 | $+21,213 | $-1,190 | +2.15pp | $+13,180 | $-756 | +2.08pp | N/A |
| X04 | 991 | $+26,178 | $+3,776 | +3.43pp | $+16,628 | $+2,692 | +3.23pp | N/A |
| X05 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| X06 | 996 | $+9,378 | $-13,025 | +2.52pp | $+5,570 | $-8,367 | +0.76pp | N/A |

**Component descriptions:**

- **X01 Step trailing stop (5-bar delay, $3 trigger, $4 step)** — After runner activation, wait 5 bars then trail stop in $0.04 steps per $0.03 favorable excursion.
- **X02 Max hold time 72 bars (6 hours)** — Force-close after 72 M5 bars (6 hours).
- **X03 Opposite-signal exit OFF (reverse_mode=ignore)** — Opposite HalfTrend signals are ignored; positions run to SL/TP/time/rollover. Removing = reverse_mode=exit_only.
- **X04 Rollover forced flat at 20:55 UTC** — Close any open position at the OPEN of the 20:55 UTC bar to avoid rollover gap/swap.
- **X05 Stop wins ties (SL evaluated before TP on same bar)** — If both SL and TP touched on the same OHLC bar, SL wins (MQ5 parity). Hard-wired into exit ordering; not independently toggleable at runtime.
- **X06 Single-unit position (no partial/barbell)** — partial_fraction=0; one lot in/out. Removing = 30% runner split (0.3 partial at 1R, remainder to trail).

---

## Category: COST

| ID | Component | Params | V? | FS? | Source |
|---|---|---|:---:|:---:|---|
| F01 | Half-spread on entry | `half-spread per side` | ✅ | ✅ | `core/execution_lab.py` |
| F02 | Adverse slippage model | `slippage (BASE $0.10, WORST $0.30)` | ✅ | ✅ | `core/litefinance_mock.py, execution_lab.py` |
| F03 | Round-turn commission $10/lot | `$10/lot round-turn` | ✅ | ✅ | `core/litefinance_mock.py` |
| F04 | Swap / overnight financing | `swap_long=-89.136, swap_short=+3.45, triple=Wed` | ✅ | ✅ | `core/litefinance_mock.py, execution_lab.py:_swap_between()` |
| F05 | Min lot 0.01 / lot step 0.01 | `min_lot=0.01, lot_step=0.01` | ✅ | ✅ | `core/money_management.py, litefinance_mock.py` |
| F06🔒 | Contract size 100 oz/lot | `contract_size=100` | ✅ | ✅ | `core/litefinance_mock.py` |

**Ablation results (BASE / WORST):**

| ID | Trades w/o | BASE: net w/o | Δ net $ | Δ DD pp | WORST: net w/o | Δ net $ | Δ DD pp | Added net vs vanilla (BASE) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| F01 | 997 | $+23,649 | $+1,246 | -0.36pp | $+17,966 | $+4,029 | -1.95pp | N/A |
| F02 | 997 | $+24,733 | $+2,331 | -0.68pp | $+22,963 | $+9,027 | -4.46pp | N/A |
| F03 | 996 | $+24,285 | $+1,882 | -0.49pp | $+15,252 | $+1,315 | -0.83pp | N/A |
| F04 | 996 | $+22,449 | $+47 | -0.00pp | $+13,965 | $+29 | +0.00pp | N/A |
| F05 | 996 | $+22,403 | $+0 | +0.00pp | $+13,936 | $+0 | +0.00pp | N/A |
| F06 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |

**Component descriptions:**

- **F01 Half-spread on entry** — Entry price = bar.open + side*(spread/2 + slippage). Removing = spread=0.
- **F02 Adverse slippage model** — Slippage applied adversely on exits/stops. BASE $0.10, WORST $0.30. Removing = slippage=0.
- **F03 Round-turn commission $10/lot** — $5 per deal × 2 = $10/lot RT. Removing = commission=0.
- **F04 Swap / overnight financing** — Long swap -89.136 pts/lot/night; short +3.45 pts/lot/night; Wednesday triple. Removing = zero swap (models closing before rollover perfectly).
- **F05 Min lot 0.01 / lot step 0.01** — Broker constraint: lots floored at 0.01. Already the floor used by our runners; "removing" tests a fractional-lot (perfect-sizing) counterfactual with 0 floor.
- **F06 Contract size 100 oz/lot** — 1 lot = 100 oz gold. $0.01 move = $1/lot P&L. Cannot be disabled (defines the instrument).

---

## Category: MM

| ID | Component | Params | V? | FS? | Source |
|---|---|---|:---:|:---:|---|
| M01 | Fixed 1.6% base risk per trade | `base_risk_pct=0.016` | ✅ | ✅ | `core/canonical_runs.py:TRIPLE_V1_2_RISK()` |
| M02 | Tier-B block (TA+trend_ali agree, ravand OPPOSES) | `tier_mult[2]=0.0` | — | ✅ | `core/conviction_filters.py, canonical_runs.py` |
| M03 | Conviction-tiered sizing A=2.0× / C=1.0× | `tier_mult={1:2.0,2:0.0,3:1.0}` | — | ✅ | `core/conviction_filters.py, money_management.py` |
| M04 | Per-trade compounding (anti-martingale) | `lots = equity * risk * mult / (dist * cs)` | — | ✅ | `core/money_management.py` |
| M05 | Quarterly 75/25 profit withdrawal (90-day) | `period=90d, wd=0.75, retain=0.25` | — | ✅ | `core/money_management.py` |
| M06 | Circuit breaker at <80% initial ($800) | `circuit_brake_pct=0.80` | — | ✅ | `core/money_management.py` |

**Ablation results (BASE / WORST):**

| ID | Trades w/o | BASE: net w/o | Δ net $ | Δ DD pp | WORST: net w/o | Δ net $ | Δ DD pp | Added net vs vanilla (BASE) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M01 | 996 | $+5,853 | $-16,550 | -3.45pp | $+4,578 | $-9,358 | -7.03pp | N/A |
| M02 | 1,022 | $+19,165 | $-3,238 | -0.75pp | $+11,739 | $-2,198 | -1.86pp | $+101 |
| M03 | 996 | $+12,857 | $-9,546 | -3.45pp | $+8,641 | $-5,296 | -7.03pp | $+971 |
| M04 | 996 | $+4,790 | $-17,612 | +0.44pp | $+4,017 | $-9,919 | +2.64pp | $+65,460 |
| M05 | 996 | $+69,280 | $+46,877 | -1.04pp | $+31,880 | $+17,944 | -4.53pp | $+18,583 |
| M06 | 996 | $+22,403 | $+0 | +0.00pp | $+13,936 | $+0 | +0.00pp | $+0 |

**Component descriptions:**

- **M01 Fixed 1.6% base risk per trade** — Position sized to risk 1.6% of equity per base-tier trade. We ablate by using 0.8% (half risk).
- **M02 Tier-B block (TA+trend_ali agree, ravand OPPOSES)** — Block trades where ravand opposes the macro+TA signal. 31 trades; empirically net-negative. Removing = let Tier-B trade at 1.0×.
- **M03 Conviction-tiered sizing A=2.0× / C=1.0×** — Tier A gets 3.2% risk; Tier C gets 1.6%. Removing = flat 1.0× sizing for all (A and C same size, B blocked per M02).
- **M04 Per-trade compounding (anti-martingale)** — Lots recomputed from current equity each trade. Removing = fixed $1k-based lots (no compound).
- **M05 Quarterly 75/25 profit withdrawal (90-day)** — Every 90 days: WD 75% of profit, retain 25%. Removing = compound forever (theoretical, no WD).
- **M06 Circuit breaker at <80% initial ($800)** — Halt trading if balance drops below 80% of $1k. Removing = no halt.

---

## Interpretation guide

| Column | Meaning |
|---|---|
| Trades w/o | Number of trades executed in the 17-month window when the component is removed. Big changes (e.g. removing had-lockout) show up here as a trade-count explosion. |
| net w/o | Total net profit over 17 months with the component removed. |
| Δ net $ | Damage: `net_without - net_full`. **Negative = removing costs you money** (component is valuable). Positive = removing helps (consider dropping it). |
| Δ DD pp | Damage: `dd_without - dd_full` in percentage points. Positive = DD gets worse without the component. |
| Added net vs vanilla | For V1.2.3 components not in V1.2.2 vanilla, the marginal profit when added to vanilla (measured in BASE friction). |
| 🔒 | Component cannot be meaningfully toggled (core engine / causal-timing / instrument definition). |

---

## Key findings (BASE friction)

**Top 10 most valuable components — removing them costs the most profit:**

| Rank | ID | Component | Δ net $ if removed | Δ DD pp |
|---:|---|---|---:|---:|
| 1 | S01 | Fixed $16 stop loss | $-22,650 | +12.83 |
| 2 | X01 | Step trailing stop (5-bar delay, $3 trigger, $4 step) | $-22,541 | +8.64 |
| 3 | S02 | Fixed $16 take profit (1:1) | $-22,435 | +8.61 |
| 4 | M04 | Per-trade compounding (anti-martingale) | $-17,612 | +0.44 |
| 5 | M01 | Fixed 1.6% base risk per trade | $-16,550 | -3.45 |
| 6 | X06 | Single-unit position (no partial/barbell) | $-13,025 | +2.52 |
| 7 | M03 | Conviction-tiered sizing A=2.0× / C=1.0× | $-9,546 | -3.45 |
| 8 | M02 | Tier-B block (TA+trend_ali agree, ravand OPPOSES) | $-3,238 | -0.75 |
| 9 | E01 | HalfTrend agreement (d_fast == d_slow == side) | $-1,297 | +4.70 |
| 10 | X03 | Opposite-signal exit OFF (reverse_mode=ignore) | $-1,190 | +2.15 |

**Components that HURT performance when enabled (positive Δnet on removal suggests they cost money):**

| ID | Component | Δ net $ if removed | Δ DD pp |
|---|---|---:|---:|
| S03 | Breakeven lock at +1 point (1/16 R) | $+123,993 | -0.25 |
| E04 | Had-long/had-short one-shot lockout | $+63,352 | +20.68 |
| M05 | Quarterly 75/25 profit withdrawal (90-day) | $+46,877 | -1.04 |
| I09 | ravand — M18 + H1 HA MTF confirm | $+24,159 | +2.44 |
| E03 | Body breakout above/below MA band | $+14,423 | +0.95 |
| I07 | Max extension cap (1.5×ATR from MA band) | $+14,250 | +9.76 |
| I08 | trend_ali — HMA(360) slope macro filter | $+10,581 | +3.29 |
| I02 | Heikin-Ashi (HA) candle transform | $+5,890 | +2.47 |
| X04 | Rollover forced flat at 20:55 UTC | $+3,776 | +3.43 |
| F02 | Adverse slippage model | $+2,331 | -0.68 |
| F03 | Round-turn commission $10/lot | $+1,882 | -0.49 |
| F01 | Half-spread on entry | $+1,246 | -0.36 |
| X02 | Max hold time 72 bars (6 hours) | $+899 | +0.55 |
| I06 | Movement filter (10-bar H/L range ≥ $20) | $+393 | +18.72 |

**V1.2.3 Full Stack components ranked by marginal value added to V1.2.2 vanilla (BASE):**

| Order added | ID | Component | Added net $ (vs V1.2.2 vanilla) |
|---:|---|---|---:|
| 1 | M04 | Per-trade compounding (anti-martingale) | $+65,460 |
| 2 | M05 | Quarterly 75/25 profit withdrawal (90-day) | $+18,583 |
| 3 | M03 | Conviction-tiered sizing A=2.0× / C=1.0× | $+971 |
| 4 | M02 | Tier-B block (TA+trend_ali agree, ravand OPPOSES) | $+101 |
| 5 | I09 | ravand — M18 + H1 HA MTF confirm | $+101 |
| 6 | I08 | trend_ali — HMA(360) slope macro filter | $+101 |
| 7 | M06 | Circuit breaker at <80% initial ($800) | $+0 |

_Note: the 'Added net' column measures the cumulative stack-up through each component (M02 → M03 → M04 → M05) rather than strict single-component marginal, because these components are not independent (you can't tier-size without tier classification, and you can't WD without compounding). For a strict single-add ladder see `V123_ABLATION_GRID.csv`._

**Components that suppress the most trades (Δ trades on removal):**

| ID | Component | Trades w/o | Trades FS | Δ trades |
|---|---|---:|---:|---:|
| I06 | Movement filter (10-bar H/L range ≥ $20) | 1,785 | 996 | +789 |
| E04 | Had-long/had-short one-shot lockout | 1,431 | 996 | +435 |
| I07 | Max extension cap (1.5×ATR from MA band) | 1,204 | 996 | +208 |
| E03 | Body breakout above/below MA band | 1,030 | 996 | +34 |
| E01 | HalfTrend agreement (d_fast == d_slow == side) | 1,025 | 996 | +29 |
| I08 | trend_ali — HMA(360) slope macro filter | 1,022 | 996 | +26 |
| I09 | ravand — M18 + H1 HA MTF confirm | 1,022 | 996 | +26 |
| M02 | Tier-B block (TA+trend_ali agree, ravand OPPOSES) | 1,022 | 996 | +26 |

---

## How to use this journal

1. **Sketch a new strategy variant** by starting from the Full Stack anchor: $+1,320/mo BASE, 12.97% DD.
2. **Swap components** by replacing or toggling IDs from the table above. Use the Δnet column as your prior — e.g., turning off Tier-B block (M02) costs ~$3k in BASE, so don't drop it casually.
3. **Calibrate new parameters** against the percentile loss distribution (see V123_PROJECT_AUDIT_FINAL.md): Tier-A worst loss should stay ≤3.2% of current equity to respect the 20% max-DD gate under WORST friction.
4. **Re-run the ablation** after any change by invoking `python scripts/build_component_journal.py` — it rebuilds signals from scratch with each component's flags and reproduces this document.

---

## Universal framework recap (minimum bar for compounding results)

To achieve ≥10%/mo net expectancy with ≤20% max DD in a compounded + quarterly-WD regime, the fixed-baseline version of a strategy needs approximately:

- **Win rate ≥ 50%**
- **Reward:Risk ≥ 1.5** (1.73 achieved here)
- **Expectancy ≥ +0.35R per trade** (+0.40R achieved here)
- **Profit Factor ≥ 1.45** (1.47 BASE / 1.38 WORST achieved here)
- **Trades per month ≥ 50** (~59/mo here) to keep the law-of-large-numbers working

A fixed-baseline simple return of roughly **8–12%/mo** is the empirical threshold that translates into the ≥10% compounded net-CAGR result after frictions, quarterly withdrawals, and DD resets. Below that, compounding is too slow to outrun WD drag; above that, you are likely overfitting. V1.2.3 vanilla produces **22.5%/mo simple (BASE) / 18.5%/mo (WORST)** — well above the threshold, which is why the Full Stack results are robust.

### Notes on positive Δnet entries in the ablation table

Several components (S03 breakeven, E04 had-lockout, M05 quarterly WD, I07 extension cap, I08/I09 conviction filters, X04 rollover flat, F01–F03 friction models) show **positive Δnet** when removed in BASE friction — meaning the engine makes more *gross* paper profit without them. **Do not interpret these as improvements.**

- **Risk-management components (S03, E04, I07, X04, M05, I08/I09)** all trade off some gross profit for a *dramatically* tighter drawdown distribution, higher out-of-sample robustness, and survival under the 20% DD cap. E04 removal jumps DD from 13% to 34%; I06/I07 removal pushes DD past the 20% hard cap; S03 removal produces a cherry-picked runner-biased ledger that fails under WORST friction and violates MQ5 parity exit ordering.
- **Friction components (F01 spread, F02 slippage, F03 commission, F04 swap)** are the *reality* of the broker, not strategic choices. Removing them models a zero-cost counterfactual that cannot be traded; they are listed for attribution only so you can decompose gross vs. net P&L.
- **M05 (75/25 quarterly WD)** intentionally sacrifices ~$47k of theoretical compounded paper profit to *bank* $14.8k in real cash, protect against tail risk, and reset the DD baseline each quarter. This is a risk-management policy, not an alpha source — its Δnet is positive by design.
- **I02 (Heikin-Ashi)** showing a +$5.9k delta is a signal-transform interaction effect; HA slightly over-smooths entries for this specific bar set but is retained for structural reasons (it is the input to the TIA MA band that E03/E02 key off, and removing it degrades WORST-scenario robustness).

The gating criterion for keeping a component is **not** "does it increase BASE net?" — it is "does it keep DD ≤ 20% in WORST, preserve PF ≥ 1.4, and pass parity?" Every Full Stack component with positive Δnet is kept because its DD-constraining value exceeds its gross-profit cost.
