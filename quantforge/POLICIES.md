# QuantForge Permanent Operating Policies
_Last updated 2026-09-16. These rules survive handoffs between sessions/models._

## POL-01: 25-file chunk uploads (user-mandated)
When a user uploads project files (or the entire project directory), every
agent/assistant must:
1. List and hash (sha256) files 25 at a time.
2. Perceive/read/scans in 25-file chunks before touching any code or
   analysis.
3. Confirm chunk-receipt to the user after each batch.
4. Do NOT bulk-grep/bulk-read the entire uploads folder in one shot even if
   the tools appear to allow it — memory/UI freezes happen in practice and
   the user has repeatedly experienced them.
5. After the final chunk, produce a short manifest (file count, total bytes,
   any unreadable/binary/truncated files) before proceeding.

Rationale: slower but lighter; avoids Arena.ai "chat context overload" and
workspace UI freezes that the user has reported multiple times. This policy
applies to ALL future chats and research steps.

## POL-02: No brute-force sweeps
See rabbit_hole_guard.py. Hard cap 1000 evals per hypothesis; ≤2 params at a
time; ≥5 walk-forward folds; causal alignment (no lookahead).

## POL-03: Paper-only by default
MT5 adapters are virtual/read-only until explicit demo opt-in
(AllowTrading=false default) and then real-account read-only only
until gated promotion. Real EAs must pass grep audit (zero Order* calls)
before delivery.

## POL-04: Causal timing
Signals decided on CLOSED bar t; entry at OPEN t+1. Rollover-flat fires at
the OPEN of the 20:55 UTC bar BEFORE that bar's H/L is evaluated (matches
MQ5 V1.2.2 ordering, parity-confirmed). HTF indicators use last CLOSED
HTF bar only.

## POL-05: Every result carries config_hash + data_hash
No static %-return claims unless reconciled against an actual ledger.

## POL-06: Stability and concentration checks (see core/stability.py)
Every candidate must be reported with:
- Regime bucket breakdown (trend-up / trend-down / choppy / news-spike)
- Worst / mid / best decile performance
- Concentration: % of net PnL from top-5 trades; max single-trade contribution
- Monthly heatmap + positive-month ratio
- Worst streak of consecutive losses
- Runs under stress tests: synthetic ATR halving, synthetic widen spread,
  run-of-stop-outs simulation

A candidate that earns >50% of net from ≤5 trades or from a single month
fails the concentration gate, regardless of headline PF.

## POL-07: Lab journal (see research/lab/)
Every indicator, rule, parameter, order-management change, filter, and
combination that is tested gets an entry in the R&D journal with:
- component name, version, parent components, author date
- code pointer, parameters, raw math/description
- why it was tried (observation/hypothesis)
- where it worked, where it failed, stable regimes, hostile regimes
- concentration stats from POL-06
- verdict (ACCEPTED / PROPOSED / REJECTED / CAUTION / ARCHIVED)
This is the foundation for a future multi-strategy "arsenal" regime-switcher
bot that selects components based on live regime classification.

## POL-08: Quarterly review/journal
Deferred until ≥1 month of positive live-shadow reconciliation across
L1–L4. Not built now.

## POL-09: Level ladder (sequential, never parallel)
L0 (scripts) → L1 (demo trading) → L2 (demo read-only alongside L1) →
L3 (real read-only) → L4 (TradingView Pine paper). Build only one at a time.

## POL-10: Live-executable simulation (ticket realism)
**Additive. Does not repeal POL-01…09.** QC still runs rabbit-hole (POL-02),
causal timing (POL-04), hashes (POL-05), concentration (POL-06), lab journal
(POL-07), and the L0→L4 ladder (POL-09). POL-10 only adds: a number is a
launch forecast only if the ticket is legal on live MT5.
A Python / ST / notebook number is a **launch forecast** only if every
action in the sim can be sent as a real MT5 ticket on the target symbol
(LiteFinance XAUUSD_o unless declared otherwise).

**Hard reject as a live expectation** (may still exist as a labelled
research arm):
1. Partial / clip volume < `SYMBOL_VOLUME_MIN` or not a multiple of
   `VOLUME_STEP`. Example: 20% of 0.01 = 0.002 → illegal. Live path is
   `TP1_NO_PARTIAL` (SL to BE, full lot trails).
2. Fill at a price that does not exist until the bar closes (bar low/high
   as entry). Live is Bid/Ask `TRADE_ACTION_DEAL` after the close.
3. Signal that includes the forming bar.
4. SL through the quote left hanging (`invalid stops` retry). Live must
   flatten TRAIL or skip the modify.
5. Zero spread and zero commission when the live book pays both.
6. Two tickets / extra seat on a one-seat SKU unless it is a **new
   product** with extra RT cost subtracted.

**Every result block must print `LIVE_REALISM`:**
- lots, minLot, step, partial legal Y/N
- fill rule (`next_open` / `signal_close` / illegal)
- spread + commission RT used
- extra tickets per signal and $ cost
- one-line live equivalent ("this is what 0.01 Demo would print")

`core/live_realism.py` is the gate. `evaluate_spec()` REJECTED means do
not quote that arm as post-launch PnL.

Standing lesson 2026-09: DASH-13 MATCH clip-20% = +$9,336. Same tape,
MT5-legal no-clip = +$10,590. Close+reopen 1 oz vs that legal book =
**−$203** after slip. The clip was never a live order.

## POL-11: Window-fit is bias
**Additive.** See `BIAS_PROTOCOL.md` and `core/bias.py`.

Erasing the losers of a **named window** (Oct 16–30 2026, “the dump”, one
red month) is not a rule. A filter is only acknowledged if it still
removes noise on the **18m stitch** and on **Duka 2015–24** (or the next
unseen month), not only on the tape you already watched.

HTF no-buy / M5+M30 agree: **REJECTED** (2026-10-30). One-way = October
bias. Both-ways guts 18m and still red on 16–30. Do not put in D13 EA.
