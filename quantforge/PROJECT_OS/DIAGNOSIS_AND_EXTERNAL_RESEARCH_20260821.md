# Fresh Diagnosis + External Research — V1.2.2 / V1.2.3 Full Stack

_2026-08-21. Ground-up re-diagnosis, no recombining of existing project components._
_Data: 100,022 M5 bars, 2025-01-22 → 2026-06-23; golden_q BASE ledger (997 trades)._

## 0. Two corrections to my own work — read first

**I published two broken metrics this session and caught both. Both are retracted.**

| Claim | Why it was wrong | Corrected |
|---|---|---|
| "Exit efficiency is 10.8% — the biggest inefficiency" | Measured MFE over a fixed 72-bar window on **all** signals including losers, and used a wrong timestamp convention | **Median winner efficiency = 0.980** |
| "Golden ledger times are server (UTC+3)" | Assumed. Testing both conventions: UTC-no-shift matched **997/997** with **0** impossible values; the −3h version matched 899/997 with **53.9%** impossible (efficiency >1) | Ledger times are **raw file time = MT5 server time**; `load_ohlc` labels them UTC, which is cosmetically wrong but internally consistent |

Note for the record: `compare_parity.py:parse_time` subtracts 3h with the comment
*"Server is UTC+3 → subtract 3h to get UTC (matches golden which is UTC+3hr)"*.
That comment is wrong, but the shift is applied to **both** sides so comparisons
still cancel correctly. Cosmetic, not a live bug.

## 1. GAP 2 — EXIT EFFICIENCY — **RETRACTED, NOT A GAP**

Per-trade profit efficiency (exit P&L ÷ that trade's MFE over its actual holding
window), winners only — the standard definition:

| | V1.2.2 |
|---|---:|
| Median winner efficiency | **0.980** |
| p75 | 0.987 |

Industry benchmarks (journalplus, traderssecondbrain, consistent across sources):
**>0.75 excellent · 0.50–0.74 good · 0.25–0.49 below average · <0.25 poor.
Retail typical is 0.35–0.55.**

**V1.2.2's exits sit at 0.98 — top of the excellent band, roughly double retail
typical.** The stepped trailing stop is doing its job almost perfectly. There is
no meaningful money to be recovered here, and the widely-recommended fix
("set targets from MFE percentiles, trail at 50% of median MFE") would
almost certainly make it *worse*.

The p25 of 0.054 is the interesting tail: a quarter of winners give back ~95% of
their peak. Those are trailing-stop exits that rode a spike and gave it back.
Worth a look someday, not a headline.

## 2. GAP 1 — STOP SIZING vs VOLATILITY — **REAL, BUT UNPROVEN**

The frozen $16 structural stop has silently drifted as gold repriced:

| Quarter | Mean ATR14 | $16 stop in ATR | Trades | Quarter P&L |
|---|---:|---:|---:|---:|
| 2025Q1 | 4.27 | **3.82×** | 12 | −$74.74 |
| 2025Q2 | 5.70 | 2.98× | 105 | $120.03 |
| 2025Q3 | 4.83 | 3.50× | 25 | $69.69 |
| 2025Q4 | 6.57 | 2.62× | 221 | $2,012.35 |
| **2026Q1** | **10.33** | **1.95×** | 385 | **$14,245.17** |
| 2026Q2 | 6.83 | 2.52× | 249 | $6,277.94 |

The stop was designed at ~3.8×ATR and is now ~2.0–2.5×ATR. In % terms it shrank
from 0.546% to 0.351% of price.

**But I cannot claim this is harmful, and the naive test is circular.** The
"set stop at winners' p90 MAE" rule from the MQL5 excursion-analyzer article
cannot be applied here: winners' MAE is **censored by the stop itself** — any
trade whose MAE exceeded $16 was stopped and reclassified as a loser. Winners'
p90 MAE = $13.46 purely because $16 is the cutoff. That is a tautology, not
evidence.

Uncensored evidence (excursion study on raw signals with no stop) shows median
adverse excursion rising to $29.16 in 2026Q1 against a $16 stop. So the stop is
firing inside normal noise more often than it used to.

**And yet 2026Q1 — the quarter with the tightest effective stop — was by far the
most profitable ($14,245 of $22,650 total).** A tighter stop in a high-volatility
trending regime may be *helping*, not hurting. This must be settled by controlled
test, not by argument.

## 3. GAP 3 — SESSION CONCENTRATION — **REAL**

| Best hours | Trades | Total P&L | Mean |
|---|---:|---:|---:|
| 07 | 21 | $3,700.72 | $176.22 |
| 18 | 64 | $2,925.45 | $45.71 |
| 16 | 96 | $2,833.23 | $29.51 |
| 11 | 39 | $2,409.58 | $61.78 |

| Worst hours | Trades | Total P&L | Mean |
|---|---:|---:|---:|
| 09 | 38 | −$1,472.11 | −$38.74 |
| 06 | 19 | −$1,105.22 | −$58.17 |
| 22 | 29 | −$687.20 | −$23.70 |
| 13 | 29 | −$657.34 | −$22.67 |

**52% of all profit comes from 22% of trades, concentrated in four hours.** Hour 07
alone contributes $3,700 from 21 trades.

This is the most actionable finding, and also the most dangerous to act on: with
21 trades in the best bucket, an hour filter is exactly the kind of thing that
back-fits beautifully and dies forward. Any session filter must be predeclared,
walk-forward tested across folds, and sized against the trade count in each bucket.

## 4. External research — solutions ranked by adoption and evidence

Searched: TradingView, MQL5, quant blogs, systematic-trading vendors, journal
platforms. Ranked by breadth of adoption **and** quality of reported evidence.

| # | Solution | Adoption | Reported evidence | Applies to |
|---|---|---|---|---|
| 1 | **ATR-multiple stop (2.0–2.5×)** | Highest — Turtles, Seykota, Jerry Parker, near-universal in systematic trend following | quant-signals: 2.0× best of 48 strategies, PF 1.26 avg; volatilitybox: 595 symbols, premature stop-outs −34% vs fixed | GAP 1 |
| 2 | **Chandelier Exit (HH22 − 3×ATR22)** | Very high, standard TV indicator | volatilitybox head-to-head: WR 51.3%, expectancy +$0.81, maxDD −10.2% — best of 4 methods tested | GAP 1 |
| 3 | **Hybrid ATR with $ floor/cap** | Moderate, favoured by professional futures shops | kjtradingsystems: prevents 3×ATR crude-oil stops ranging $240→$15,000 | GAP 1 |
| 4 | **MFE-percentile targets + trail activation** | High among journal-driven discretionary traders | journalplus/traderssecondbrain: lifts capture 40%→65-75%, +30-60% net | **N/A — we are already at 0.98** |
| 5 | **Winners' p90 MAE stop rule** | Growing (MQL5 excursion analyzer, Sweeney's original MAE work) | XAUUSD worked example, 1,382 trades | **Circular here** — see §2 |
| 6 | **Session/time-of-day filter** | Very high in FX retail; contested among quants | Widely reported; little rigorous published evidence | GAP 3 |

**The single most important thing this research surfaced** is the dissenting
result, not the consensus one. kjtradingsystems, who actually ran the comparison
across many strategies and markets:

> *"ATR stops outperformed dollar stops **66% of the time**, though performance
> differences were often minimal. In **one-third** of cases, dollar stops actually
> performed better... the conventional wisdom of 'always use ATR stops' is not
> universally supported."*

and

> *"Testing showed the **'no stop' case** (using only strategy exit rules) often
> performed better than both dollar stops and ATR stops."*

That matters enormously here. V1.2.2 already has a sophisticated exit engine
(runner activation, BE lock, stepped trail, max-hold) — it is much closer to the
"no stop, strategy exits" case that tested best than to a naive fixed-stop
system. The prior that ATR stops will help is therefore **weaker** for this
strategy than the general literature suggests.

## 5. What I have NOT done, and why

I have not run the solution sweep. Two reasons, both about not wasting your time
on a number that will not survive:

1. **The diagnosis moved twice in one session.** Testing solutions against a
   diagnosis I have already had to correct twice would compound the error. The
   corrected picture — exits excellent, stop drift real but possibly benign,
   session concentration real but thin-sampled — is materially different from
   where I started.
2. **Sweeping ATR multipliers is exactly the move that killed HX-004/005/006.**
   The literature's own advice (varrd, on overfitting) is to count SL/TP
   optimisation tests toward the total test count K and apply corrections —
   which is precisely what D-004/CP-C-014 blocks until the trial count is
   reconstructed.

## 6. Proposed next step — one controlled experiment, not a sweep

```
HX-010  ATR-PROPORTIONAL STRUCTURAL STOP
predeclared arms (4 only, no grid):
   A  frozen $16 fixed              (control)
   B  2.0 x ATR14
   C  2.5 x ATR14
   D  Chandelier: HH22 - 3 x ATR22
protocol : design on 2025-01-22..2026-02-28; holdout 2026-03-01..2026-06-23
           opened ONCE; 5-fold walk-forward; report all four arms regardless
accept   : beat control on BOTH holdout PF and worst-fold PF, else REJECT
watch    : 2026Q1 is the tightest-stop AND most profitable quarter -- if B/C
           lose there, the drift is benign and GAP 1 closes as NOT-A-DEFECT
```

Session filter (GAP 3) should wait until after HX-010 — with 21 trades in the
best hour bucket it is the highest overfit risk of anything on the table.

## 7. On adding an "external research level" to the project

Worth doing, but it needs guard rails or it becomes a bias amplifier. Proposed
as a Project OS addition once HX-010 completes:

- Every external claim enters as `EXT-nnn` with **source, sample size, and
  whether the source sells the solution** (four of the six sources above do).
- Adoption count is **not** evidence. Record it separately from measured evidence.
- Any externally-sourced idea enters the normal hypothesis lifecycle
  (`PROPOSED → PREDECLARED → OFFLINE_TESTED → HOLDOUT_TESTED`) — no shortcuts
  because "everyone uses it".
- Contradicting sources must be recorded, not discarded. The kjtradingsystems
  dissent above is more valuable than the five sources agreeing with each other.
