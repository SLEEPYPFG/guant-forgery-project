# V1.2.3 Full Stack — MT5 ⇄ Python Parity Findings

_Session SESS-2026-08-18-REHYDRATE · Audit AUD-006 · 2026-08-18_
_Evidence: `uploads/20260817.log` (MetaTester, 2,949 lines) vs
`reports/parity_golden/BASE/` (frozen Python golden)._
_User approvals this turn: (1) full stack is canonical, (2) doc errata approved,
(3) parity execution approved._

---

## VERDICT

> **The signal engine ports correctly. The money-management layer does not.**
>
> MT5 fires the same trades as Python — 949/997 on the identical 5-minute bar,
> **100% side agreement**. But MT5 realises **$9,589 gross where Python makes
> $23,155** on the same window, because the EA **floors** lot size to the lot
> step while Python **rounds** it.

## 1. Why the original comparison failed (answered: yes, it was the new candles)

| | Python golden | MT5 run |
|---|---|---|
| Data window | 2025.01.22 13:35 → **2026.06.23 04:10** | 2025.01.22 → **2026.08.14** |
| Bars | 100,022 | 110,567 |
| Trades | 997 | 1,077 |

`data/raw/GOLD m5.txt` — the Python canonical dataset — **ends 2026-06-23 01:10**.
The MT5 tester ran ~7½ weeks further because it had live broker history. Those
extra candles produced **113 extra trades**. Clipping the MT5 ledger to the
golden cutoff removes the whole discrepancy in scope. Your diagnosis was right.

Note the extra period is the Jul/Aug **cooling regime** flagged in the Charter:
those 113 trades took the run from +$9,589 to +$8,559 net after WD — the newest
candles are roughly break-even-to-negative, which is the regime rotation the
shadow was designed to observe.

## 2. Signal-engine parity — STRONG PASS

Matched by entry bar (not by index) on the common window:

| Check | Result | Verdict |
|---|---|---|
| Golden trades in window | 997 | — |
| MT5 trades in window | 964 | — |
| **Same exact entry bar** | **949** (95.2% of golden) | STRONG |
| **Side (LONG/SHORT) agreement** | **949 / 949 = 100.0%** | **PASS** |
| Exit bar within ±1 bar | 940 / 949 (99.1%) | PASS |
| Tier agreement | 867 / 949 (91.4%) | PARTIAL |
| Golden-only trades | 48 | see §4 |
| MT5-only trades | 15 | see §4 |

Perfect side agreement across 949 independent trades cannot happen by accident.
TIA bands, dual HalfTrend, movement filter, ATR extension cap, stop placement,
runner activation, trailing, max-hold and rollover-flat are all faithfully
ported. **The first trade matches to the cent**: both engines enter LONG
2025.02.07 16:40, tier 3, 0.01 lots, exit stop, PnL −$16.13.

## 3. P0 DEFECT — lot sizing floors instead of rounds

Reconstructed each MT5 entry's tracked cash from the log and tested both
rounding rules against the frozen formula
`lots = cash × 0.016 × TierMult / (16.0 × 100)`:

| Hypothesis | Matches |
|---|---|
| MT5 uses **FLOOR**(raw / 0.01) × 0.01 | **1,075 / 1,077 = 99.8%** |
| MT5 uses ROUND(raw / 0.01) × 0.01 | 597 / 1,077 = 55.4% |

Python golden rounds. Worked example, trade #3:
cash $967.74, Tier A → `967.74 × 0.016 × 2.0 / 1600 = 0.01935 lots`.
Python rounds → **0.02**. MT5 floors → **0.01**. Exactly half the position.

Consequences over the common window:

| | Python golden | MT5 |
|---|---|---|
| Median Tier-A lots | 0.08 | **0.05** |
| Median Tier-C lots | 0.04 | **0.02** |
| Gross PnL | **$23,154.76** | **$9,588.73** |
| Lots identical on matched trades | — | 194 / 949 (20.4%) |

The bias is one-directional and compounds: every under-sized trade lowers
tracked cash, which lowers the next trade's size. **MT5 delivers ~41% of the
modelled return.** Nothing is wrong with the signals — the account just never
grows at the modelled rate.

**Disposition:** `VERIFIED_DEFECT`, P0, class `FIX`. Requires a CP (source
change), not errata. Fix candidates — needs source review of
`QF_V123_ST_SingleFile.mq5` / `..._Level1_DemoTrading.mq5` sizing block vs
`core/money_management.py`:
1. change the EA to round-half-up at the lot step (match Python), **or**
2. change Python to floor (match broker-realistic behaviour) and **re-baseline
   every golden and every projection**.

Option 2 is the honest one if brokers truly floor — but it would cut the
headline $23K figure to roughly $9.6K. **This decision is yours and it is
material.** Do not treat the current $23K projection as achievable until it is
resolved.

## 4. P1 — Tier classifier disagrees on 8.6% of trades

82 of 949 matched trades get a different tier, near-symmetrically
(42 A→C, 40 C→A). Tier drives a 2× risk multiplier, so this is real money.

| golden ↓ / MT5 → | Tier A | Tier C |
|---|---|---|
| **Tier A** | 212 | 42 |
| **Tier C** | 40 | 655 |

Tier comes from `trend_ali` HMA(360) + `ravand` M18/H1 MTF Heikin-Ashi. The
symmetry points at **higher-timeframe bucket alignment or feed differences**,
not a logic inversion. `DELIVERY_V1_2_3_STATUS.md` records that ravand bucket
alignment was already rewritten once to match pandas `resample(label='right',
closed='right')`. Needs targeted review (batch B015/B016).

## 5. P2 — stop-tie classification is a model difference, not a bug

| Exit reason | Python golden | MT5 |
|---|---|---|
| stop | 643 | 873 |
| **stop_tie** | **262** | **2** |
| rollover | 52 | 49 |
| time | 39 | 40 |

Python works on bar OHLC and cannot know whether the stop or the target was
touched first, so it applies the pessimistic "stop wins ties" rule 262 times.
MT5 replays **real ticks** and knows the true order, so it almost never needs
the tie rule. Both still exit as stops (643+262 = 905 ≈ 873+2). This is the
expected and *desirable* consequence of a conservative backtest. No action —
but the parity gate should compare `stop + stop_tie` as one bucket rather than
enforcing `exit_stop_tie` within ±3, which is unsatisfiable by construction.

## 6. Unresolved — two different drawdown definitions coexist

| Source | Friction | Net | Max DD |
|---|---|---|---|
| `GOLDEN_Summary.json` BASE | $0.35 / $0.03 | $23,154.89 | **19.41%** |
| `V123_COMPONENT_JOURNAL.md` Full Stack BASE | $0.30 / $0.10 | $22,403 | **12.97%** |
| `GOLDEN_Summary.json` WORST | $0.65 / $0.30 | $13,936.21 | **24.81%** |
| `V123_COMPONENT_JOURNAL.md` Full Stack WORST | $0.65 / $0.30 | $13,936 | **17.13%** |

The WORST row is the smoking gun: **identical friction, identical net to the
dollar, but 17.13% vs 24.81% drawdown**. These are two different measurements,
not a typo. `GOLDEN_Periods.csv` `pmdd_pct` peaks at **19.41%** (intra-quarter
mark-to-market), which matches your recollection of "19". The journal figure is
likely closed-trade equity DD. Someone must declare which is canonical.
Raised as `CLM-030`, P1, `UNRESOLVED_DO_NOT_DELETE`.

## 7. Errata applied (approved by user this turn)

| ID | File | Change | Pre-hash → Post-hash |
|---|---|---|---|
| E-ERRATA-DOC-001 | `MT5_DELIVERY/PARITY_TEST_QUICKSTART.md` | Step 3 date range pinned to 2025-01-22 → 2026-06-23 EXACTLY; removed "or the full range visible on your chart"; added `trades = 997` pre-check | `147e90be8b52a563` → `3296fc421224c86b` |
| E-ERRATA-DOC-002 | `MT5_DELIVERY/DELIVERY_V1_2_3_STATUS.md` | BASE/WORST expectation row corrected to golden values ($23,154.89 / 19.41%; $13,936.21 / 24.81%) with provenance note | `7f24b0c524b9dad0` → `f4dcc6b94536c4ea` |

Behavioural impact: **none** — both are Markdown documentation. No `.mq5`,
`.mqh`, `.py`, `.json` or data file was touched. Rollback = restore the
pre-hashes.

## 8. Gate status

`compare_parity.py` was executed (approved) against both the full and clipped
reconstructed ledgers. Both return `RESULT: FAIL`, correctly — driven by the
sizing defect (§3), the tier deltas (§4) and the unsatisfiable `stop_tie`
check (§5). **The gate is doing its job.** It must not be relaxed to force a
PASS; §3 must be fixed first.

Reconstructed artifacts (derived from the log, clearly marked non-native):
`uploads/parity_run/BASE/` (964 trades, clipped) and
`uploads/parity_run/BASE_FULLRUN/` (1,077 trades, as executed).
Real `Ledger.csv`/`Summary.txt` from the tester were never returned; these were
rebuilt from 1,077 ENTRY/EXIT log pairs. Any future run should ship the native
CSVs instead.

## 9. Next action

```text
NEXT_ACTION: Decide the sizing convention (§3) — round (match Python) or
             floor (match broker), then file the CP against the EA or the
             Python engine accordingly.
WHY NOW:     Every projection in the project depends on it. Attaching L1/L3
             before this is resolved means shadowing a model you know is
             mis-sized by ~2x.
BLOCKED ON:  User decision. Also §6 (which DD definition is canonical).
DO NOT:      Attach any EA to any chart, or enable InpAllowTrading, until the
             gate passes on the corrected basis.
```

---

# ADDENDUM — Replaying the real MT5 fills under Python's two rules

_Requested 2026-08-18: "apply lot sizing + quarterly 75/25 to the MT5 log and see what happens."_

## Method

Every MT5 trade's PnL is linear in lot size (price move × 100 oz, $10/RT/lot
commission, per-lot swap), so per-lot economics are recoverable exactly:
`pnl_per_lot = pnl / lots`. The **real MT5 fills** (real-tick entry/exit prices,
real spreads, real slippage) are then re-sized under Python's rule
`lots = ROUND(cash × 0.016 × TierMult / 1600)` and re-compounded through the
90-day 75/25 withdrawal chain using MT5's own period boundaries.

**Simulator validated on both sides before use:**

| Replay | Simulated net | Published net | Error |
|---|---|---|---|
| Golden ledger, ROUND + 75/25 | $23,154.76 | $23,154.89 | **$0.13** |
| MT5 log, FLOOR + 75/25 | $8,558.96 | $8,559.21 | **$0.25** |

(Withdrawal/final split differs slightly on the golden replay because MT5's
period boundary timestamps are used throughout; total net is the invariant and
it matches.)

## Finding 1 — MT5 already implements the 75/25 rule correctly

The log shows withdrawals firing at every 90-day boundary, totalling
**$6,934.14** across 6 settlements, exactly matching the EA's own SUMMARY line.
The quarterly rule is **not** a source of divergence. Only sizing is.

| Period end | Profit | Withdrawn (75%) | Next start |
|---|---|---|---|
| 2025.04.22 | $13.50 | $10.13 | $1,003.38 |
| 2025.07.21 | $130.26 | $97.70 | $1,035.94 |
| 2025.10.20 | $481.99 | $361.49 | $1,156.44 |
| 2026.01.19 | $688.22 | $516.16 | $1,328.49 |
| 2026.04.20 | $6,979.38 | $5,234.54 | $3,073.34 |
| 2026.07.20 | $952.16 | $714.12 | $3,311.38 |

## Finding 2 — Results on the golden window (964 common trades)

| Scenario | Trades | WR | PF | Net | Withdrawn | Final | Intra-Q DD |
|---|---:|---:|---:|---:|---:|---:|---:|
| **A** MT5 as executed (FLOOR) | 964 | 52.28% | 1.459 | **$9,588.73** | $7,191.55 | $3,397.18 | 17.52% |
| **B** MT5 fills + ROUND sizing | 964 | 52.28% | 1.467 | **$15,364.68** | $11,523.51 | $4,841.17 | **19.56%** |
| **C** Python golden | 997 | 51.15% | 1.481 | **$23,154.76** | $17,366.07 | $6,788.69 | **19.20%** |

Fixing sizing alone recovers **+$5,776 (+60%)** — but leaves MT5 at 66% of the
modelled return. **Sizing is the largest single factor, not the only one.**

**Drawdown lands where you remembered.** Once MT5 is sized like Python, its
intra-quarter DD is **19.56%** against golden's **19.20%** — agreement inside
0.4pp. That corroborates 19.41% as the real drawdown of this strategy and
further discredits the ~13% figure corrected by E-ERRATA-DOC-002.

## Finding 3 — Full decomposition of the $13,566 gap

| Step | Net | Contribution | Share |
|---|---:|---:|---:|
| A — MT5 as executed (FLOOR) | $9,588.73 | — | — |
| B — + ROUND lot sizing | $15,364.68 | **+$5,775.95** | **43%** |
| B1 — + golden tier labels (82 corrections) | $18,637.50 | **+$3,272.82** | **24%** |
| B2 — + the 48 golden-only trades | $22,405.53 | **+$3,768.03** | **28%** |
| C — golden (residual fill/tie economics) | $23,154.76 | +$749.23 | 6% |

So the gap is **not** one bug. It is:
1. **43% sizing** — floor vs round (P0, mechanical, fixable in one line).
2. **24% tier misclassification** — the HMA(360)/ravand conviction filter
   disagreeing on 82 trades. Larger than it looks because Tier A carries 2×
   risk; a wrong tier is a 2× sizing error on that trade.
3. **28% missing trades** — 48 signals Python takes that MT5 never fired
   (against 15 MT5-only). Feed/history differences, not necessarily a defect.
4. **6% residual** — real-tick fills vs modelled OHLC fills and the
   stop-tie convention. This is the only part that is genuinely irreducible,
   and it is small — which is good news for the execution model.

## Interpretation

The strategy **is** the same strategy on MT5 — 100% side agreement over 949
trades, and once the money-management layer is aligned the drawdown profile
matches to 0.4pp. What differs is entirely in the sizing/classification layer
sitting on top of the signals, and roughly two-thirds of it (items 1 and 2) is
correctable engineering rather than market reality.

Realistic expectation setting: even with a perfect sizing fix and a perfect
tier fix, MT5 would land near **$22.4K vs the modelled $23.2K** on this window —
i.e. the model is achievable to within ~3% *if* items 1 and 2 are fixed. As it
stands today, live behaviour tracks at **41%** of the projection.

## Next action

```text
NEXT_ACTION: Draft CP to align lot rounding (P0, 43% of the gap), then
             investigate the tier classifier's 82 disagreements (P1, 24%).
DO NOT:      Attach L1/L3 or enable trading until item 1 is fixed and the
             gate is re-run on the corrected basis.
OPEN:        Which DD definition is canonical (CLM-030) — evidence now
             strongly favours the ~19.4% intra-quarter figure.
```

---

# ADDENDUM 2 — I was wrong about tick history. Root causes identified.

_User challenged the "feed/history" attribution of the 48 missing trades. The
challenge was correct. Tested rather than assumed; retraction below._

## Retraction

Addendum 1 attributed the 48 golden-only trades to LiteFinance tick history
differing from `GOLD m5.txt`, and warned the ~28% they represent might be
unrecoverable. **That was unsupported speculation and it is wrong.**
Classifying each of the 48 against what the EA logged at that exact bar:

| Cause | Count | Fixable? |
|---|---:|---|
| MT5 still holding a position at that bar | **37** | **YES** — see §A |
| MT5 classified the signal **Tier B** and blocked it | **10** | **YES** — same tier defect as §4 |
| No trace in the log | **1** | Unknown — the only feed candidate |

**47 of 48 are code, not market.** At most 1 trade (~$70 of a $13,566 gap) is
attributable to data differences.

## §A — Root cause of the 37: an unapproved legacy patch Python never had

`QF_V123_ST_SingleFile.mq5` line 320:

```mq5
if(closedThisBar && sig!=0){ Log("SIG_REJECT_EXIT_SAME_BAR"); sig=0; }
```

The EA refuses to open a new position on the same bar it closed one. A grep of
`core/*.py` finds **no equivalent rule** — the Python engine happily re-enters
on the exit bar. The EA is enforcing a constraint the canonical model does not
have. The log fired `SIG_REJECT_EXIT_SAME_BAR` **50 times**, and **36 of the 37**
overlap-blocked signals had *exactly zero* bars of overhang — i.e. Python
entered on precisely the bar MT5 was exiting.

This rule is **LP-004**, recorded in `02_REGISTERS.md` §H as a pre-Project-OS
patch with approval history `PARTIAL`, compile status `UNVERIFIED`, and
behavioural validation `UNVERIFIED (core logic change; needs LONGRUN parity
re-check)`. That re-check was never performed, and the rule was carried
forward from V1.2.2 into the V1.2.3 stack. **The Project OS predicted this
exact failure and it went unactioned.**

## §B — Contributing factor: stop exits are stamped one bar late

| Exit reason | n | MT5 exits exactly +1 bar later |
|---|---:|---:|
| `stop` | 613 | **94.5%** |
| `stop_tie` | 249 | **92.4%** |
| `rollover_flat` | 48 | 0% |
| `time` (max hold) | 38 | 0% |
| overall | 949 | 85.2% |

Time-based exits are **bar-perfect**; only the stop-detection path lags. The
signature — evaluate the prior closed bar, stamp the current one — points at
the `r[n-2]` / `r[n-1]` indexing in the bar handler, not at the fill logic.

**Economically the lag is nearly free**: median per-lot PnL difference across
the 949 matched trades is **+$0.50 per lot** (≈$0.005/oz on a $1,600 stop).
The fills agree. The damage is indirect — a position that lingers one extra
bar collides with rule §A and cancels the next signal.

## Revised gap attribution

| # | Cause | Share | Fixable | Nature |
|---|---|---:|---|---|
| 1 | Lot sizing floors instead of rounds | 43% | **YES** | one line |
| 2 | Tier classifier disagrees (82 + 10 blocked) | 24%+ | **YES** | HMA/ravand alignment |
| 3 | Same-bar re-entry block (LP-004) + 1-bar stop lag | 28% | **YES** | remove unapproved rule; fix bar indexing |
| 4 | Real-tick vs OHLC fills, stop-tie convention | ~6% | Partly | median $0.50/lot; tails only |
| 5 | Genuinely unexplained | 1 trade | — | possible feed |

**≈94% of the $13,566 gap is correctable engineering.** The earlier claim that
"your honest ceiling is closer to ~$19K than $23K" is **withdrawn** — it rested
on the mistaken tick-history attribution.

## Revised next action

```text
NEXT_ACTION: One CP covering three EA defects, in this order of value:
             (1) lot rounding      -> +$5,776  (43%)
             (2) remove LP-004 same-bar block + fix stop-bar indexing -> ~28%
             (3) tier classifier alignment -> ~24%
WHY ORDER:   (1) and (2) are deterministic and independently verifiable.
             (3) needs investigation of HTF bucket alignment first.
VALIDATION:  Re-run ST on the EXACT golden window; expect trades -> ~997 and
             net -> ~$23K. Gate must PASS on its own tolerances, unmodified.
STOP_IF:     trades still < 990 after (2) -- would mean a second blocking rule.
NOTE:        LP-004 removal changes trade population. It is a core logic
             change and requires a CP, not errata.
```

---

# ADDENDUM 3 — Gap closed at the source. CP-C-021 implemented.

## The real root cause was in Python, not only the EA

`core/money_management.py` line 204:

```python
lots = max(min_lot, rd / (dist * costs.contract_size))   # continuous, never quantized
```

`scripts/parity/gen_parity_golden.py` line 123:

```python
led_out.insert(5, "lots", led["lots"].round(2))          # rounds for DISPLAY only
```

**The canonical model sizes positions in continuous fractional lots** — 0.01935
lots, 0.0138 lots — quantities no broker will accept. The exported golden ledger
rounds them to 2dp for display, which hid the assumption: every `lots` column in
every report looks broker-legal while the PnL behind it was not.

So this was never purely "the EA has a bug". The EA and the model disagreed
because **the model was unphysical and the EA was compensating in the most
punitive direction available (floor).**

## Measured, by running the canonical engine three ways on the same 100,022 bars

| Lot rule | Trades | Net | Withdrawn | Final | DD | PF | vs model |
|---|---:|---:|---:|---:|---:|---:|---:|
| **CONTINUOUS** (current canonical) | 997 | **$23,154.89** | $15,167.99 | $8,986.90 | 19.41% | 1.481 | — |
| **ROUND 0.01** (proposed) | 997 | **$22,650.56** | $14,826.53 | $8,824.04 | 18.92% | 1.478 | **−2.2%** |
| **FLOOR 0.01** (EA today) | 997 | **$13,017.89** | $8,502.04 | $5,515.85 | 18.85% | 1.469 | **−43.8%** |

The CONTINUOUS row reproduces the published golden **to the cent**
($23,154.89 / $15,167.99 / $8,986.90 / 19.41%), which validates the harness.

Two headline conclusions:

1. **The strategy's projection survives contact with a real broker.** Quantizing
   to LiteFinance's 0.01 step costs only **2.2%**. $23.2K → $22.7K. The model is
   essentially achievable.
2. **Flooring costs 43.8%** — $10,137 of $23,155. This independently confirms the
   43% figure derived from the MT5 log by a completely different method (log
   replay). Two methods, same answer.

Trade count is identical (997) in all three — sizing never touches signals.

## CP-C-021 — changes applied

### Python (behaviour-preserving by default)

`core/money_management.py` — added `lot_step`, `lot_round`, `max_lot` to
`PeriodicWithdrawalConfig`, defaulting to `None` so **every previously generated
artifact still reproduces bit-identically** (verified: default run = $23,154.89).
Quantization applies only when `lot_step` is set.

| File | Pre-hash | Post-hash |
|---|---|---|
| `core/money_management.py` | `de3126df610fd9a9` | `bd7acf02a0ed62a3` |

### MQ5 — all four V1.2.3 EAs, version 1.233/1.232/1.231 → **1.234**

Two new inputs, both defaulting to Python-parity behaviour:

```mq5
input bool InpRoundLotsHalfUp     = true;   // false restores legacy floor
input bool InpBlockSameBarReentry = false;  // true restores legacy LP-004 rule

double RoundLot(double l){
   double q = InpRoundLotsHalfUp ? MathFloor(l/InpLotStep + 0.5) : MathFloor(l/InpLotStep);
   return NormalizeDouble(MathMax(InpMinLot,MathMin(InpMaxLot,q*InpLotStep)),2);}
```

| File | Pre-hash | Post-hash |
|---|---|---|
| `QF_V123_ST_SingleFile.mq5` | `0035c47fa1d8b2c6` | `3e3a6c675f045c14` |
| `QF_Triple_SR_V1_2_3_StrategyTester.mq5` | `509c047ed014024f` | `754019d75a70c1c2` |
| `QF_Triple_SR_V1_2_3_Level1_DemoTrading.mq5` | `29bffe9016f47ec3` | `4b162e44a7be7ac8` |
| `QF_Triple_SR_V1_2_3_Level3_RealReadOnly.mq5` | `61eb025405a3cafc` | `b4f36c5b930ae361` |

Verified on all four: `floor_left = 0`, both inputs declared exactly once, both
fixes present, version 1.234. Rollback = restore the pre-hashes.

**Both legacy behaviours are preserved behind flags** — flip
`InpRoundLotsHalfUp=false` and `InpBlockSameBarReentry=true` to reproduce the
2026-08-17 run exactly.

## Expected result of the next Strategy-Tester run

Run BASE on **2025-01-22 → 2026-06-23 exactly**, defaults (both new inputs at
their defaults):

| Metric | Old run | Expected now | Target |
|---|---:|---:|---:|
| Trades | 964 (in window) | **~997** | 997 |
| Net after WD | $9,589 | **~$22,000–22,700** | $22,650 (quantized) / $23,155 (frozen golden) |
| Intra-Q DD | 17.5% | **~19%** | 18.92% |

**The gate will still FAIL against the frozen golden** — it is pinned to the
unquantized $23,154.89. That is now a *known* 2.2% modelling delta, not a defect.
Recommended: regenerate a quantized golden into a **new** directory
(`reports/parity_golden_q/`) as the realistic target, leaving the frozen set
untouched as the historical baseline.

## Still open (not fixed by CP-C-021)

- **Tier classifier**, 82 disagreements + 10 wrongly Tier-B-blocked (~24% of the
  original gap). Requires HTF bucket-alignment review. **Untouched.**
- **Stop exits stamped one bar late** (94.5% of stops). Economically ~$0.50/lot,
  but it interacts with re-entry. Left alone deliberately — with the same-bar
  block now off, its blocking side-effect largely disappears; fixing the
  indexing at the same time would confound the next run's attribution.
- **Nothing is compiled.** These four files have not been through MetaEditor.
  D-010 applies: compile is the next validation action, and compile success
  authorises nothing else.

---

# ADDENDUM 4 — Quantized golden generated; two more parity defects found (CP-C-022)

## 1. Quantized golden reference — `reports/parity_golden_q/`

`scripts/parity/gen_parity_golden.py` is now parameterised (`--out`,
`--lot-step`, `--lot-round`, `--max-lot`). **Defaults are unchanged**, so
running it bare still reproduces the frozen set exactly.

| File | Pre-hash | Post-hash |
|---|---|---|
| `scripts/parity/gen_parity_golden.py` | `67299f5b259b33b0` | `a07967f3248123b8` |

Generated with `--lot-step 0.01 --lot-round round --max-lot 1.0`:

| Scenario | Trades | WR | PF | Net | DD | vs frozen |
|---|---:|---:|---:|---:|---:|---:|
| BEST | 997 | 51.45% | 1.494 | $24,532.30 | 19.15% | — |
| **BASE** | 997 | 51.15% | 1.478 | **$22,650.56** | 18.92% | −2.2% |
| MID | 997 | 50.65% | 1.455 | $19,667.50 | 19.76% | — |
| WORST | 1005 | 49.65% | 1.384 | $15,404.12 | 24.95% | **+10.5%** |

WORST *improves* under quantization — rounding is symmetric, so it sometimes
sizes up; only flooring is uniformly punitive.

**Frozen golden verified untouched** — `reports/parity_golden/BASE` still reads
`net_pnl_after_wd = 23154.89`. Use `parity_golden_q` as the realistic target and
keep the frozen set as the historical baseline.

## 2. Tier classifier — investigated, two real defects, honest limits

### Defect A — HMA smoothing period off by one (VERIFIED)

| Implementation | Code | `sqrt(360)=18.9737` → |
|---|---|---|
| SRB original (source of truth) | `int(np.sqrt(length))` | **18** |
| `core/conviction_filters.py` | `int(np.sqrt(p))` | **18** |
| MQ5 (both copies) | `(int)MathRound(MathSqrt(p))` | **19** ✗ |

`research/srb/ARCHIVE_SRB_PRO_V1/lib.txt` lines 2385 / 2908 both use
`int(np.sqrt(...))`. Python matches the original; **MQ5 was wrong.** Measured
impact: `trend_ali` differs on **367 / 100,022 bars (0.37%)** — real but small.

### Defect B — ravand HTF bucketing is off by one bucket (VERIFIED)

`DELIVERY_V1_2_3_STATUS.md` claims the bucket alignment "exactly matches pandas
`resample(label='right', closed='right')`". **It does not.** Integer division
`sec / per_sec` is `closed='left'` — a bar stamped exactly on an HTF boundary
lands in the *next* bucket instead of closing the current one. On H1 that
mis-assigns every :00 bar; on M18 every third boundary bar. Fixed to
`(sec - 1) / per_sec`.

This is a stronger candidate than Defect A for the bulk of the 82 tier
disagreements, because it shifts the *completed-candle* boundary that both the
M18 and H1 Heikin-Ashi states depend on.

### What I could NOT establish

I attempted to attribute all 82 disagreements by recomputing tiers externally.
**That harness is not trustworthy** — it reproduced only 613/924 of the golden
ledger's own tiers, because `classify_tiers` runs on the engine's signal frame
whose row indexing differs from the raw M5 frame. So:

- Defect A's ~2-trade impact is an **estimate from an unreliable harness**, not
  a measurement.
- Defect B's impact is **unquantified**. The logic error is certain; the dollar
  value is not.

Properly attributing the remaining disagreements requires instrumenting the
engine to export per-entry `trend_ali`/`ravand` values alongside the tier.
Logged as the next investigation, not claimed as done.

## 3. CP-C-022 — changes applied

Version 1.234 → **1.235** on all four EAs.

| File | Pre-hash | Post-hash |
|---|---|---|
| `QF_V1_2_3_Conviction.mqh` | `03449148f276e60e` | `4a9a29b0ef86b1b0` |
| `QF_V123_ST_SingleFile.mq5` | `3e3a6c675f045c14` | `af78c33f9f5a44ea` |
| `QF_Triple_SR_V1_2_3_StrategyTester.mq5` | `754019d75a70c1c2` | `26dc4005d817b2a2` |
| `QF_Triple_SR_V1_2_3_Level1_DemoTrading.mq5` | `4b162e44a7be7ac8` | `5a183a72c45c4478` |
| `QF_Triple_SR_V1_2_3_Level3_RealReadOnly.mq5` | `b4f36c5b930ae361` | `0a61c89fcfae4a98` |

Global residual scan: zero occurrences of `MathRound(MathSqrt` or
`bucket = sec / per_sec` remain anywhere in `MT5_DELIVERY/`.

**Caveat:** unlike CP-C-021, these two are **not behind flags**. They are
correctness fixes to match the documented source of truth, so the legacy
behaviour is not preserved. Rollback = restore the pre-hashes above.

## 4. Cumulative state

| # | Defect | Status |
|---|---|---|
| 1 | Lot flooring (43.8%) | **FIXED** — CP-C-021, flagged |
| 2 | Same-bar re-entry block / LP-004 (~28%) | **FIXED** — CP-C-021, flagged |
| 3 | Python continuous lots (unphysical model) | **FIXED** — quantization opt-in + `parity_golden_q` |
| 4 | HMA `sq` 19 vs 18 | **FIXED** — CP-C-022 |
| 5 | ravand `closed='left'` vs `'right'` | **FIXED** — CP-C-022 |
| 6 | Stop exits stamped 1 bar late | **OPEN** — deliberate, ~$0.50/lot |
| 7 | Residual tier disagreements | **OPEN** — needs engine instrumentation |
| 8 | Which DD definition is canonical (CLM-030) | **OPEN** — user decision |

**Nothing has been compiled.** Five files changed and none has been through
MetaEditor. D-010 stands: compile is the next validation action and it
authorises nothing further. Expected next run (BASE, exact golden window,
defaults): **~997 trades, ~$22,000–22,700 net, ~19% DD**, graded against
`parity_golden_q`.

---

# ADDENDUM 5 — SRB Pro source-of-truth re-verified. One fix confirmed, one assumption broken.

_User clarified SRB Pro is a **Python bot run from Visual Studio** using the
MetaTrader5 Python API — not an EA — and supplied the sources._

## Provenance: the uploaded sources are NEWER than the project's archive

| File | Uploaded | Archived in project | Same? |
|---|---:|---:|---|
| `lib.txt` | 149,233 B | 144,982 B | **NO — differs** |
| `indicators.txt` | 103,613 B | 100,743 B | **NO — differs** |
| `mt5.txt` | 42,856 B | 41,589 B | **NO — differs** |
| `modifyPosition.txt` | 4,164 B | 4,051 B | **NO — differs** |
| `srbPro.txt` | 4,688 B | 4,688 B | identical |

`research/srb/ARCHIVE_SRB_PRO_V1/` is a **stale snapshot**. Any prior finding
that cited it should be re-checked against `/home/user/uploads/`.
`srbPro.txt` is confirmed as the live bot entrypoint (`import lib`,
`import MetaTrader5 as mt5`, stop-flag/settings files) — a live execution
harness, so `lib.txt` is genuinely the production indicator library.

## Defect A (HMA) — CONFIRMED at the authoritative source

Previously justified from `ssl_hybrid`, a *different* function. Now verified
against `trend_ali` itself (`lib.txt:3124`), which defines its own local HMA:

```python
def calc_hma(data, period):
    half_period = int(period / 2)        # 180
    sqrt_period = int(np.sqrt(period))   # int(18.9737) = 18
```

and its signal is `hull[i] > hull[i-2]` → long, else short — exactly the
`shift=2` comparison both ports use. Identical in `lib.txt` **and**
`indicators.txt`.

**Verdict: `int()` truncation → 18. Python was right; MQ5's `MathRound` → 19
was wrong. CP-C-022 Defect A stands, now properly sourced.**

## Defect B (ravand) — my fix is right for PARITY, but the Python port itself is questionable

The real `ravand` (`lib.txt:2695`, identical in `indicators.txt`):

```python
def ravand(symbol, tf):
    first = trend_alert(symbol, '1h', tf)[-1]     # MTF routine, NOT a plain H1 HA read
    sec   = heikin_ashi(symbol, '18m', 3)[-1]     # 18m HA candle direction
    if   sec['close'] > sec['open'] and first == 'long':  return 'long'
    elif sec['close'] < sec['open'] and first == 'short': return 'short'
    else: return False
```

`core/conviction_filters.ravand_signal()` implements: *"resample M5 to M18 and
H1, build Heikin-Ashi on each, require both bullish (or both bearish)."*

Two substantive differences from the original:

1. **The H1 leg is not a plain Heikin-Ashi direction read.** The original calls
   `trend_alert(symbol,'1h',tf)` (`lib.txt:2280`) — a multi-timeframe routine
   that builds HA on *both* timeframes and maps each low-TF candle to its
   containing high-TF candle via a `candle_index` helper anchored to the
   22:00 UTC forex open. The port replaced this with a simple "is the last
   completed H1 HA bullish". Related, but **not the same function**.
2. **`[-1]` vs last-completed.** The live bot reads the most recent candle,
   which under the MT5 Python API is normally the *forming* one. The port
   deliberately uses the last **completed** candle. That is a defensible
   causality improvement — arguably the port is *safer* than the original —
   but it is a behavioural difference, not a faithful port.

### What this means for CP-C-022 Defect B

My `(sec-1)/per_sec` change makes the **MQ5 agree with `core/conviction_filters.py`**.
For *parity* — "does MT5 behave like our Python canonical?" — that is still
correct and I am leaving it in place.

But it does **not** establish that either implementation matches SRB Pro. The
bucket-alignment fix is parity work; the port fidelity question is separate and
now open.

## What I am NOT doing without your decision

I will **not** change `core/conviction_filters.py` to match the original
`ravand`. Doing so would redefine Tier A/B/C membership, and that would
invalidate:

- the Tier-B permanent block (justified by "+$22,541 from removing Tier B"),
- `V123_COMPONENT_ABLATION.csv` and the whole component journal,
- every golden set including the `parity_golden_q` generated today,
- the 30/90 and quarterly 75/25 studies.

That is a strategy-definition change, not a parity fix, and it needs an explicit
decision.

**Three options:**

| Option | Action | Cost |
|---|---|---|
| **1. Keep the port** | Declare `conviction_filters.ravand_signal` canonical *by design*; document it as "SRB-inspired, causally hardened", stop calling it a port of ravand | Free. Research stays valid. |
| **2. Faithful re-port** | Implement `trend_alert('1h', tf)` properly and re-run everything | Re-baselines all V1.2.3 research |
| **3. Test both** | Run the faithful version as a challenger against the incumbent on the same window | One engine run; decides on evidence |

I recommend **3**, then 1 or 2 on the result. It is the only option that answers
the question rather than assuming it.

## Corrected status

| # | Defect | Status |
|---|---|---|
| 4 | HMA `sq` 19 vs 18 | **FIXED & SOURCE-VERIFIED** |
| 5 | ravand bucket `closed='left'` | **FIXED for parity** — port fidelity now open |
| 9 | `research/srb/ARCHIVE_SRB_PRO_V1/` is a stale snapshot | **NEW** — refresh from uploads via CP |
| 10 | `conviction_filters.ravand_signal` diverges from SRB `ravand` | **NEW, OPEN** — user decision required |

---

# ADDENDUM 6 — Objective locked: MT5 must reproduce Python. Status and the one blocker.

_User decision, 2026-08-18: the goal is that V1.2.3 Full Stack **behaves
identically on MT5 as it does in the Python tests/robots**, so that correct
operation on external platforms and charts can be verified._

## Governance consequence

**Python is canonical by definition. MT5 must match it.** This closes the
open item from Addendum 5: whether `conviction_filters.ravand_signal` is a
faithful port of SRB Pro's `ravand` is a *research-provenance* question and is
now **OUT OF SCOPE** for the parity effort. `core/conviction_filters.py` is the
specification, warts and all. CP-C-022's ravand bucket fix — which aligns MQ5
to that spec — is therefore correct and stays.

Item 10 (port fidelity) is **PARKED**, not cancelled. It should be revisited
only after parity is achieved, and never by silently editing the classifier.

## Parity scorecard

| # | Defect | Effect | Status |
|---|---|---|---|
| 1 | Lot flooring vs Python's sizing | 43.8% of the gap | **FIXED** (CP-C-021, flagged) |
| 2 | LP-004 same-bar re-entry block, absent in Python | ~28% | **FIXED** (CP-C-021, flagged) |
| 3 | Python's continuous fractional lots (unphysical) | model −2.2% | **FIXED** (opt-in quantization + `parity_golden_q`) |
| 4 | HMA `sq` 19 vs 18 | 0.37% of bars | **FIXED** (CP-C-022, source-verified) |
| 5 | ravand bucket `closed='left'` vs `'right'` | unquantified | **FIXED** (CP-C-022) |
| 6 | **Stop exits stamped ~1 bar late (94.5% of stops)** | ~$0.50/lot direct | **OPEN — BLOCKED** |
| 7 | Residual tier disagreements | ~24% of the gap | OPEN, needs instrumentation |
| 8 | Which DD definition is canonical (CLM-030) | reporting only | OPEN, user decision |

## Why #6 is blocked, stated plainly

I attempted three independent harnesses to locate the one-bar stop lag. **All
three were unreliable and I am not going to guess a fix into the EA:**

1. *External tier recomputation* — reproduced only 613/924 of the golden
   ledger's own tiers (the engine's signal frame is indexed differently from the
   raw M5 frame). Discarded.
2. *Ledger-derived per-lot economics* — golden `lots` are display-rounded, so
   `pnl/lots` re-injects the rounding. Usable for ranking, not for absolutes.
3. *Stop-touch reconstruction against `GOLD m5.txt`* — classified 72.8% of clean
   fixed-stop trades as "2+ bars late", which is not an indexing lag. The test is
   contaminated: MT5's entry price differs from Python's (different feed and
   spread), so the stop level being tested is not Python's stop level.

Reading the code, Python's loop is unambiguous — manage-then-enter, exit tested
against the current row's OHLC, exit stamped at that row's time, `pos.bars`
incremented before the test. What cannot be settled by reading alone is which
bar the EA is actually testing at the same wall-clock, because
`ProcessBar(r[n-2])` depends on whether `r[n-1]` is the forming or last-closed
bar in the tester's `CopyRates` view.

**Resolving this needs the EA's own per-bar output, which we do not have.**

## What I need from the next run

The EA already writes `Equity.csv` — one row per closed bar — which is exactly
the missing evidence. Run the tester and return **all four** files:

```
Tester/files/QF_V123_ST_BASE/
    Ledger.csv      <- trade-by-trade
    Equity.csv      <- per-bar cash/mtm/period   *** the one that unblocks #6 ***
    Periods.csv     <- the 75/25 WD chain
    Summary.txt     <- aggregate
```

Run settings — this matters, the previous run's window is why the gate could
never pass:

| Setting | Value |
|---|---|
| EA | `QF_V123_ST_SingleFile` (v1.235, recompile first) |
| Symbol / TF | `XAUUSD_o` / M5 |
| Model | Every tick |
| **Date range** | **2025-01-22 → 2026-06-23 EXACTLY** (not "today") |
| Inputs | all defaults (`InpRoundLotsHalfUp=true`, `InpBlockSameBarReentry=false`) |

Grade against **`reports/parity_golden_q/BASE`** (quantized, $22,650.56), not
the frozen set.

Expected if fixes 1–5 landed: **~997 trades, ~$22,000–22,700 net, ~19% DD.**
With `Equity.csv` in hand I can diff Python's bar-by-bar state against the EA's
and locate #6 exactly instead of inferring it.

## Reminder

Five source files changed today and **none has been compiled**. D-010 stands:
compile is the next validation action; it authorises no attachment, no
`InpAllowTrading=true`, and no live action.

---

# ADDENDUM 7 — VERIFICATION RUN (2026-08-20). Parity essentially achieved. Two of my findings retracted.

Evidence: `uploads/{Ledger.csv, Equity.csv, Periods.csv, Summary.txt}` +
`uploads/20260820.log`. EA `QF_V123_ST_SINGLE.ex5`, compiled clean, run
2025.01.22 → 2026.06.23, Every tick, real ticks, 2h34m, **zero errors**.
Inputs confirmed in log: `InpRoundLotsHalfUp=true`, `InpBlockSameBarReentry=false`.

## Headline

| | Aug 17 (before fixes) | **Aug 20 (after)** | Target (`parity_golden_q`) |
|---|---:|---:|---:|
| Trades in window | 964 | **997** | 997 |
| Net after WD | $9,589 | **$21,750.03** | $22,650.56 |
| % of target | 42.3% | **96.0%** | 100% |

## Trade-by-trade, against the real ledger

| Check | Result |
|---|---|
| Matched on **identical entry bar** | **997 / 997 = 100%** |
| Side agreement | **997 / 997 = 100%** |
| **Tier agreement** | **997 / 997 = 100%** |
| Exit reason (stop+tie merged) | **996 / 997** |
| Exit bar exact | 903 / 997 (90.6%); within ±1 bar **983 / 997 (98.6%)** |
| Per-trade PnL, identical-lot trades | **median delta $0.0000** |

**The signal engine, the tier classifier, and the exit logic are now bit-aligned.**

## RETRACTION 1 — Defect #6 (the "1-bar stop lag") does not exist

I reported that 94.5% of stop exits were stamped one bar late. **That was an
artifact of parsing the MetaTester log rather than the ledger.** The log's EXIT
line carries the *processing* bar's timestamp; `Ledger.csv` carries the true
exit bar.

Measured from the ledger: **exit-bar delta = +1 occurs ZERO times.** 903/997 are
exact, and the residual skews *negative* (80 trades at −1). Trade #1, my original
example: golden exits 19:00, MT5 exits **19:00**. Identical.

The only surviving artifact is `bars`, which is +1 on 851 trades because the EA
counts the entry bar and Python does not. **Cosmetic, no economic effect.**
Three addenda of speculation about `r[n-2]` indexing were chasing a bug that was
never in the EA. Defect #6 is **CLOSED — NOT A DEFECT**.

## RETRACTION 2 — Defect #7 (tier disagreements) is fully resolved

82 tier disagreements on Aug 17 → **0 on Aug 20**. CP-C-022 (HMA `sq` 18 not 19,
ravand `closed='right'` bucketing) fixed the tier classifier completely. I had
flagged the ravand impact as "unquantified" — it was worth all 82.

## Remaining gap: −$900.50 net (−3.98%, inside the ±5% tolerance)

Three residuals, in order of size:

### R1 — Period clock anchoring (VERIFIED DEFECT, causes the −7.2% withdrawal gap)

MT5 anchors the 90-day period clock to **the oldest bar in its 200,000-bar
`CopyRates` buffer**, not to the first bar of the evaluation window:

- Spurious `period 0` spanning **2024.01.02 → 2025.01.22** with $0.00 profit.
- All MT5 period indices therefore offset by **+1** versus Python.
- First two boundaries land ~9.5h early (`2025.04.22 01:00` vs `10:35`;
  `2025.07.21 01:05` vs `10:35`). Boundaries 3–5 coincide exactly.

Consequence: profit is sliced at different instants, so withdrawals differ
($13,758 vs $14,826, −7.2%) while final cash is *higher* ($8,992 vs $8,824).
Total wealth is nearly identical — it is an allocation difference, not a P&L
difference. **Fix: anchor `gPeriodStart` to the first bar of the tested range.**

### R2 — 16 sign-flip trades, net **+$1,667** in MT5's favour

Mostly near-zero trades crossing zero (−$0.02 → +$0.14). Two are material,
including `2026.02.02 03:00` where Python books +$363.65 on a trailed
`stop_tie` and MT5 books −$32.26. These sit at the tick-vs-OHLC resolution
boundary — the same class as the 262-vs-2 tie split. Expected, not a defect,
but worth an eyeball on the two large ones.

### R3 — Lot divergence on 432 trades

Once any trade differs, tracked cash diverges and every subsequent lot follows.
A consequence of R1/R2, not an independent defect. On the 565 trades with
identical lots the PnL delta median is **exactly $0.00**.

## Gate status against `parity_golden_q/BASE`

PASS: trades (exact), profit factor, net, final cash, exit_rollover (exact),
exit_time (exact), stop+tie combined.
FAIL: wins/losses (±12, zero tolerance), win rate (+1.21pp vs 1.0pp),
total withdrawn (−7.21%) — the last is entirely R1.

**Recommendation:** fix R1, re-run, and the withdrawal and win-rate checks
should fall in. Do not loosen the tolerances to force a pass.

## Housekeeping

`Summary.txt` and the INIT banner both report `version=1.233` although the
compiled source is v1.235 — the version string in the log/summary is a
hardcoded literal I failed to update alongside `#property version`. Cosmetic,
but it misreports provenance in the evidence files and should be fixed.

## Corrected defect table

| # | Defect | Status |
|---|---|---|
| 1 | Lot flooring | FIXED — verified |
| 2 | LP-004 same-bar block | FIXED — verified |
| 3 | Python continuous lots | FIXED — quantized golden |
| 4 | HMA `sq` 19 vs 18 | FIXED — verified (tier 997/997) |
| 5 | ravand bucket alignment | FIXED — verified (tier 997/997) |
| 6 | "1-bar stop lag" | **RETRACTED — never existed** |
| 7 | Tier disagreements | **CLOSED — 82 → 0** |
| 8 | DD definition (CLM-030) | OPEN — user decision |
| **11** | **Period clock anchored to lookback buffer** | **NEW — VERIFIED, next fix** |
| 12 | Hardcoded version string in banner/summary | NEW — cosmetic |
