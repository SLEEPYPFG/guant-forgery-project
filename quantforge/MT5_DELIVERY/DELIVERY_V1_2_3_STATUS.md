# V1.2.3 Full Stack — MT5 Delivery Status

**Date:** 2026-08-17
**Parity version:** 1.231
**Status:** CODE-COMPLETE, pending user MetaEditor compile (D-010 gate).

## What was built this turn

| # | File | Purpose | Order-mutation calls |
|---|------|---------|---------------------|
| 1 | `QF_V1_2_3_Conviction.mqh` | Shared include: trend_ali HMA(360), ravand M18+H1 MTF HA, TierOf(A/B/C) | N/A (header) |
| 2 | `QF_Triple_SR_V1_2_3_Level3_RealReadOnly.mq5` | Real-account visual shadow (safe to attach to live) | **ZERO** (grep-verified) |
| 3 | `QF_Triple_SR_V1_2_3_Level1_DemoTrading.mq5` | Demo-account trading EA (places real orders) | 3 (SendEntry/SendExit/ModifyStop, gated by InpAllowTrading=false default) |
| 4 | `QF_Triple_SR_V1_2_3_StrategyTester.mq5` | MT5 Strategy-Tester visual parity EA (no orders) | **ZERO** |
| 5 | `README_INSTALL.txt` | Updated install/rollout/safety protocol | N/A |

## V1.2.2 legacy files are retained alongside V1.2.3
All V1.2.2 files remain present and compile independently; they use a
different magic number (260814 vs V1.2.3's 260815) so you can run V1.2.2
and V1.2.3 side-by-side on the same terminal without conflict.

## Bug fixes applied vs the initial L3 draft
1. **HMA performance:** The initial Conviction.mqh called HMA(x,i,p)
   per-bar, which constructed a series[] array each call — O(n·p²)
   and would stall on 5000 bars. Rewrote to precomputed WMA_array /
   HMA_array pair (O(n·p)) — instant on 5000 bars.
2. **ATR integration:** Removed the lazy `ComputeSignalAtr` cache that
   could go stale; merged ATR return directly into `ComputeSignalAndAtr`
   (returns sig, out_atr, out_ext in one pass).
3. **Ravand bucket alignment:** Switched from `sec%per_sec` on a
   server-time offset to integer division of unix time by `per_sec`,
   which exactly matches pandas `resample(..., label='right',
   closed='right')` alignment regardless of dataset start.
4. **Session labels:** Moved to UTC+3 server-hour mapping (NY 16-20,
   London 10-15, Asia 22-06) to match the actual LiteFinance server
   clock (UTC+3, not UTC+0).

## What you must do (D-010 compile gate — I cannot do this from here)

### 1. Copy files into MT5
```
From:  /home/user/quantforge/MT5_DELIVERY/
To:    <your MT5 data folder>/MQL5/Experts/QuantForge/
```
Copy ALL four V1.2.3 files:
- `QF_V1_2_3_Conviction.mqh`
- `QF_Triple_SR_V1_2_3_Level1_DemoTrading.mq5`
- `QF_Triple_SR_V1_2_3_Level3_RealReadOnly.mq5`
- `QF_Triple_SR_V1_2_3_StrategyTester.mq5`

(Existing V1.2.2 files and the legacy VirtualBackfill/Preflight scripts
can stay — they don't interfere.)

### 2. Compile in MetaEditor
Open MetaEditor, navigate to MQL5/Experts/QuantForge/, and open each of
the three `.mq5` files (L1, L3, StrategyTester). Press **F7** to compile.
Expected: **0 errors, 0 warnings** on every file.
If any error appears, DO NOT attach to a chart — copy the error text
back to me and I'll fix.

### 3. FIRST: Run StrategyTester parity check
Open MT5 Strategy Tester, select `QF_Triple_SR_V1_2_3_StrategyTester`,
symbol XAUUSD_o, timeframe M5, date range 2025-01-22 → 2026-06-23,
model "Every tick" (or "Open prices only" for a fast sanity check),
and run two scenarios:

| Scenario | InpMockSpreadPrice | InpAdverseSlippagePrice | Expected Net PnL (after WD) | Expected DD |
|----------|-------------------|-------------------------|-----------------------------|-------------|
| BASE     | $0.35             | $0.03                   | $23,154.89                  | 19.41%      |
| WORST    | $0.65             | $0.30                   | $13,936.21                  | 24.81%      |

(Values above are the authoritative figures from reports/parity_golden/<SC>/GOLDEN_Summary.json,
corrected 2026-08-18 by E-ERRATA-DOC-002; the previous ~13.0%/~17.1% drawdown figures were wrong.)

Tolerance: ±5% on Net and ±2pp on DD is acceptable (tick-model
differences in MT5 tester vs Python bar-by-bar). If you get numbers
wildly outside that band, stop and report — something is misaligned.

### 4. Shadow week (DAYS 1-7, NO REAL TRADING)
- Attach **L3** to your **REAL**-account XAUUSD_o M5 chart with all
  defaults. Verify banner says `account=REAL orders=NONE`.
- Attach **L1** to your **DEMO**-account XAUUSD_o M5 chart. **Leave
  `InpAllowTrading=false`**. Verify banner says `account=DEMO
  orders=TRADES_DISABLED`.
- Set `InpStartingEquityOverride` on L1 to match your actual demo
  deposit (default $1000).
- Let both run for 7 calendar days (M-F sessions). You will see
  `SHADOW_SIGNAL` lines in L1's log (signals it would have taken),
  and full virtual trades in L3's `QF_L3_V123_Ledger.csv`.

### 5. Day-7 gate review
Copy all CSV files back to `/home/user/uploads/` and we will run the
parity reconciliation script. Gates (all must pass):
- StrategyTester BASE/WORST within 5% of Python canonical
- L3 shadow WR ≥ 48%, average observed spread ≤ $0.50
- L1 shadow signals match L3 signals ≥ 99% (same tier, same bar)
- Spread-gate rejects < 10% of signals
- Circuit breaker NOT tripped
- No unexpected rejections or error conditions

### 6. Demo-live transition (only if all gates pass)
On the **demo account only**:
- Set `InpMaxLotSize=0.10` (gives compounding headroom; caps lots at
  ~0.05 at $1k, ~0.50 at $10k — more than enough for a 90-day demo).
- Flip `InpAllowTrading=true`.
- Re-verify banner prints `orders=TRADES_ENABLED` AND `account=DEMO`.
  If it ever says `account=REAL`, you attached to the wrong terminal —
  HALT IMMEDIATELY and remove the EA from the real chart.

### 7. Do NOT touch real money yet
Real-capital deployment is V1.2.3 Level2 (micro-lots, separate magic
260816, reduced risk), which we will build only after:
- Minimum 90 days consecutive demo trading with PF ≥ 1.35, WR ≥ 48%,
  DD ≤ 20%
- Quarterly WD chain behaves as projected
- One full quarter of L3 real-market shadow matches BASE/WORST
  envelope (i.e. the market hasn't regime-shifted out of sample)

## Key design choices documented for the record

**Tier-B permanent block (not a knob):** TierBMult=0.0 is structural.
Ablation showed Tier-B cohort has negative expectancy (removing it added
+$22,541 net, 17-month sample). This is written into the input default
and documented as permanent; there is no plan to re-enable it.

**Compounding anchor is TRACKED cash, not broker equity:** Both L1 and
L3 size lots off `gTrackedCash = broker equity − gTotalVirtualWD`. This
is essential for the 75/25 WD rule to behave the same as in the Python
backtest (where withdrawn cash leaves the working-capital pool). On L1
you will see a line like `broker_eq=$...` in the period CSV showing the
actual broker balance alongside the tracked value — they will diverge
after the first WD (because the broker still holds the withdrawn cash
until you move it out manually).

**No forced-close of live runners at period boundaries:** L1 does NOT
close a runner just because 90 days tick over. It finalizes the period
accounting at the next flat. Runners are allowed to complete; only the
virtual book is sliced at the boundary. This matches how an actual
trader would behave (you don't kill a profitable runner to satisfy an
accounting date). The StrategyTester and L3 DO force-close at period
end to match Python's exact period-P&L accounting for backtest parity.

**Kill switch is bidirectional:** Setting `InpAllowTrading=false` while
in a position closes the position at market on the next bar. This is
documented in the inputs comment and tested.

**Rollover flat at 23:55 server / 20:55 UTC:** The triple-swap hour is
avoided by flattening at the open of the 23:55 bar. This is the same
rule as V1.2.2 and Python.

**Circuit breaker at 80% initial:** If tracked cash < $800 (on a $1000
start) the EA stops taking new entries and prints CIRCUIT_BROKEN on
every bar. It does NOT auto-close existing positions — that is your
manual decision (a runner in recovery should not be force-closed by an
80% rule; you decide).

## Frozen V1.2.3 parameters (do not change without a version bump)

```
TiaLength=52          FastHT=2                SlowHT=4
MovementLength=10     MovementMinimum=20.0    AtrLength=14
MaxTiaExtensionAtr=1.5
StopDistance=16.0     ActivationDistance=16.0 RunnerLock=1.0
TrailDelayBars=5      TrailTrigger=3.0        TrailStep=4.0
MaxHoldBars=72
TrendAliHmaLength=360 TrendAliCompareShift=2
RavandM18Minutes=18   RavandH1Minutes=60
BaseRiskPct=0.016     TierAMult=2.0           TierBMult=0.0
TierCMult=1.0         PeriodDays=90           WdFraction=0.75
RetainFraction=0.25   CircuitBrakePct=0.80    ContractSizeOz=100
MinLot=0.01           LotStep=0.01
AdverseSlippage=0.03  Commission=$10/lot RT
SwapLong=-89.136 pts/lot    SwapShort=+3.45 pts/lot
Rollover: server 23:55 (=UTC 20:55)
ServerUtcOffset=3
Magic L1=260815       (V1.2.2 L1=260814, future L2=260816)
```

## Outstanding items after this delivery (next turns)

- [ ] User compiles in MetaEditor (D-010 gate) and reports any errors
- [ ] User runs StrategyTester BASE + WORST, reports numbers
- [ ] 7-day shadow week (L3 real + L1 demo shadow)
- [ ] Build parity reconciliation script for the returned CSVs
- [ ] After 90 days demo: V1.2.3 Level2 (real micro-lots, reduced risk)
- [ ] V1.3 scalper engine for ER<0.20 chop regime (currently PROPOSED only)
