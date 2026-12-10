QuantForge MT5_DELIVERY
=======================

Files in this folder are the QuantForge EA/script set for BOTH V1.2.2 (legacy
parity baseline) and V1.2.3 Full Stack (current production). Compile in
MetaEditor, attach to XAUUSD_o, M5 chart, LiteFinance MT5.


Install steps (applies to both versions)
----------------------------------------
1. Copy all .mq5 and .mqh files to <MT5 Data>/MQL5/Experts/QuantForge/.
   (Create the QuantForge subfolder if it doesn't exist. The .mqh include
   must live in the same folder as the .mq5 experts that #include it.)
2. In MetaEditor, navigate to MQL5/Experts/QuantForge/, open EACH .mq5 file
   and press F7 (Compile). Zero errors expected. Warnings about unused
   variables in StrategyTester are harmless.
3. Allow auto-trading: MT5 menu Tools → Options → Expert Advisors → check
   "Allow algorithmic trading" and "Allow DLL imports" (no DLLs used but
   this avoids false positives).
4. In MT5 Navigator → Expert Advisors, drag the EA you want onto an
   XAUUSD_o M5 chart.
5. On the Inputs tab: KEEP ALL DEFAULTS. They are the parity-locked
   parameters. Do not change them unless you know exactly what you are
   doing.
6. For trading EAs (Level1), the "AllowTrading" input DEFAULTS TO FALSE.
   The EA will comment/compute but not trade until you set it to true.
7. After attaching, CHECK THE EXPERTS LOG for the startup banner. It must
   print the expected orders= state and account= line. STOP immediately
   if the wrong combination appears.


File inventory
--------------
=== Shared include (MUST be present for all V1.2.3 files) ===
  QF_V1_2_3_Conviction.mqh
      Implements trend_ali HMA(360) slope and ravand M18+H1 MTF HA
      confirmation plus TierOf() classifier. Version 1.230 parity with
      core/conviction_filters.py.


=== V1.2.2 (frozen parity baseline — keep for reference and rollback) ===
Scripts (one-shot, finish in seconds, no orders):
  QF_Triple_SR_V1_2_2_VirtualBackfill.mq5             -- short window Jun1→now
  QF_Triple_SR_V1_2_2_VirtualBackfill_LONGRUN.mq5     -- full-history backfill
  QF_MT5_PreflightDataCapture.mq5                     -- broker symbol+m5+tick audit
  QF_MultiTF_HistoryCapture.mq5                       -- M1/H1/D1 history dump

Read-only visual EA (Strategy Tester parity):
  QF_Triple_SR_V1_2_2_StrategyTester.mq5              -- visual parity, no orders

Level 1 (DEMO TRADING EA):
  QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5          -- PLACES ORDERS.
      Default AllowTrading=false. Hard caps 0.01 lot, 50pt spread,
      one position, magic 260814, kill switch. USE ON DEMO ONLY.

Level 3 (REAL-ACCOUNT READ-ONLY OVERSEER):
  QF_Triple_SR_V1_2_2_Level3_RealReadOnly.mq5         -- ZERO Order* calls.
      Safe on real. Logs virtual trades for parity/shadow.

Legacy (retained for reference):
  QF_Triple_SR_V1_2_2_VirtualExecutionMonitor.mq5     -- earlier monitor; use L3 now.


=== V1.2.3 Full Stack (current production set) ===
Strategy Tester (visual parity — run this FIRST to validate your MT5 build):
  QF_Triple_SR_V1_2_3_StrategyTester.mq5              -- read-only, no orders.
      Implements ENTIRE Full Stack: tiered sizing (A=2x/B=0 blocked/C=1x),
      per-trade compounding, quarterly 75/25 WD, circuit breaker @ 80%,
      full cost model (commission $10/lot RT, swap, mock spread+slip).
      Outputs QF_V123_ST_Ledger.csv, _Periods.csv, _Equity.csv, _Summary.txt.

      USAGE: In Strategy Tester, select this EA, XAUUSD_o, M5, timeframe
      2025-01-22 → 2026-06-23 (or "Every tick" model, 100000 bars),
      set InpMockSpreadPrice and InpAdverseSlippagePrice to match one of:
         BASE:   spread=0.35, slip=0.03 → expect ~$22,400 net, DD 13.0%
         SPREAD+:spread=0.50, slip=0.10
         SLIP+:  spread=0.35, slip=0.30
         WORST:  spread=0.65, slip=0.30 → expect ~$13,900 net, DD 17.1%
      If the numbers you get don't match Python canonical within ~5%,
      something is wrong with the install or broker data — STOP and
      report before running any live shadow.

Level 1 (DEMO TRADING EA for V1.2.3):
  QF_Triple_SR_V1_2_3_Level1_DemoTrading.mq5          -- PLACES ORDERS.
      Default InpAllowTrading=false (shadow mode by default).
      New magic 260815 (distinct from V1.2.2's 260814).
      Hard safety gates:
        * MaxSpreadPoints=50 ($0.50 entry gate)
        * MaxLotSize=0.01 (raise deliberately to 1.0 for compounding demo)
        * AdverseSlippagePrice=$0.03
        * Kill switch: setting AllowTrading=false while in position
          closes at market
        * Startup banner prints orders= and account= — CHECK IT
        * Circuit breaker: halts new entries if tracked cash < 80% initial
        * Tier-B signals PERMANENTLY blocked (ravand opposes trend)
      Compounding: lots = (tracked_cash × 1.6% × tierMult) / ($16 × 100oz),
      anchored to tracked working capital that deducts virtual 75/25 WDs.
      Quarterly 75/25 WD is VIRTUALLY tracked — you MANUALLY withdraw
      from the broker when flat; the EA logs "*** MANUAL ACTION ***"
      in the Events log.
      STARTING EQUITY: set InpStartingEquityOverride to your actual demo
      deposit (default $1000). The EA tracks its own book from there.

Level 3 (REAL-ACCOUNT READ-ONLY V1.2.3 OVERSEER):
  QF_Triple_SR_V1_2_3_Level3_RealReadOnly.mq5         -- ZERO Order* calls.
      Grep-verified. Safe on real accounts.
      Mirrors the Full Stack identically to L1 but uses virtual cash
      and live spread/slippage observed from the real terminal.
      Outputs QF_L3_V123_Ledger.csv, _Events.log, _Periods.csv, _Equity.csv.
      Attach to the REAL account M5 chart, leave running. It NEVER
      trades; it just computes what L1 would have done and logs it.
      This is your real-market regime sensor.


V1.2.3 parity-locked parameters (DO NOT CHANGE)
-----------------------------------------------
TiaLength=52, FastHT=2, SlowHT=4, MovementLength=10, MovementMinimum=20.0,
AtrLength=14, MaxTiaExtensionAtr=1.5, StopDistance=$16, ActivationDistance=$16,
RunnerLock=$1, TrailDelayBars=5, TrailTrigger=$3, TrailStep=$4, MaxHoldBars=72,
TrendAliHmaLength=360, TrendAliCompareShift=2, RavandM18=18min, RavandH1=60min,
TierAMult=2.0, TierBMult=0.0 (BLOCKED), TierCMult=1.0, BaseRiskPct=1.6%
(=1/7 half-Kelly), PeriodDays=90, WdFraction=0.75, RetainFraction=0.25,
CircuitBrakePct=80%, ContractSize=100oz, AdverseSlippage=$0.03,
Commission=$10/lot RT, SwapLong=-89.136 pts/lot, SwapShort=+3.45 pts/lot,
Rollover at server 23:55 (=UTC 20:55).


Safety protocol (MANDATORY rollout sequence)
--------------------------------------------
DAY 0 (compile day):
  1. Compile all 7 V1.2.3 files in MetaEditor (F7). ZERO errors.
  2. Run the StrategyTester against BASE and WORST scenarios. Verify
     NetPnL and DD are within 5% of Python canonical (BASE ~$22,400
     / DD 13%; WORST ~$13,900 / DD 17%). If not — STOP, do not attach
     to any chart; report the discrepancy.
  3. Attach V1.2.3 L3 to the REAL-account M5 chart with defaults.
     Banner must say "account=REAL orders=NONE". It will start logging
     virtual trades immediately.
  4. Attach V1.2.3 L1 to a DEMO-account M5 chart. Leave AllowTrading=false.
     Banner must say "account=DEMO orders=TRADES_DISABLED". You should
     see SHADOW_SIGNAL entries in the log — those are what it would
     have traded.
  5. Do NOT flip AllowTrading=true yet.

DAYS 1-7 (shadow week):
  - Let both EAs run for a minimum of 1 week (M-F sessions).
  - At end of each day, save the CSV files:
      * From the real-account MT5: copy QF_L3_V123_*.csv to a folder.
      * From the demo-account MT5:    copy QF_L1_V123_*.csv to a folder.
  - Compare L3 virtual trades against what you'd expect: check tier
    distribution, spread at entry, slippage mock, session mix.
  - Verify L1 SHADOW signals line up exactly with L3 virtual signals
    (they use the same Conviction.mqh — same bar should produce same
    tier on both accounts).
  - Target: ≥30 trades in the week, Tier-A ~25-30% of signals,
    Tier-B BLOCKED ~3-5%, WR in shadow ≥48%.
  - Copy all CSVs back to /home/user/uploads/ for parity analysis.

DAY 7 (gate review):
  If all of the following hold:
    (a) StrategyTester numbers matched Python canonical within 5%
    (b) L3 shadow week WR ≥ 48%, observed spread ≤ $0.50 average
    (c) L1 demo SHADOW signals match L3 ≥ 99% (same tier at same bar)
    (d) No rejects due to spread gate firing >10% of signals
    (e) Circuit breaker NOT tripped
  Then:
    (f) On demo L1, set InpMaxLotSize=0.10 (compounding headroom,
        caps lots ~0.05 at $1k, ~0.50 at $10k for demo only).
    (g) Flip InpAllowTrading=true ON THE DEMO ACCOUNT ONLY.
    (h) Verify banner now says "orders=TRADES_ENABLED" and
        "account=DEMO". If it says account=REAL you attached to
        the wrong terminal — HALT.
  If any gate fails: leave AllowTrading=false, report CSV logs,
  diagnose, fix, restart shadow week.

DAYS 8-28 (demo run, real shadow continues):
  - L1 places demo orders; L3 continues real-account virtual shadow.
  - Check daily for: unexpected rejects, stop distances, partial fills,
    commission charges, swap postings, MT5 disconnections.
  - Never increase MaxLotSize above 1.0 on demo; 0.10 is enough to
    demonstrate compounding behavior for the first few months.
  - At end of each week, copy CSV files back for reconciliation.

TRANSITION TO REAL CAPITAL: at least 90 days of consecutive demo trading
with PF ≥ 1.35, WR ≥ 48%, DD ≤ 20%, and Tier-A expectancy confirmed.
At that point we will build V1.2.3 Level2 (real micro-lots, separate
magic 260816 with reduced risk) — not in this delivery.


Output files (all in <MT5 Data>/MQL5/Files/)
--------------------------------------------
L1 V1.2.3:
  QF_L1_V123_Ledger.csv    -- real fill ledger (ENTRY_FILL / EXIT_FILL rows)
  QF_L1_V123_Events.log    -- per-event log with decisions + rejections
  QF_L1_V123_Periods.csv   -- quarterly 75/25 WD accounting (virtual)

L3 V1.2.3:
  QF_L3_V123_Ledger.csv    -- virtual entries/exits with regime metadata
  QF_L3_V123_Events.log    -- verbose event log
  QF_L3_V123_Periods.csv   -- period start/end with profit/WD/retain
  QF_L3_V123_Equity.csv    -- per-bar cash/MTM/period/tier row

StrategyTester V1.2.3:
  QF_V123_ST_Ledger.csv    -- virtual trade ledger for the test window
  QF_V123_ST_Periods.csv   -- period accounting
  QF_V123_ST_Equity.csv    -- per-bar equity
  QF_V123_ST_Summary.txt   -- single-run summary stats


Tier-B is PERMANENTLY blocked (do not treat as a tunable)
---------------------------------------------------------
The Tier-B classifier fires when the HalfTrend/TIA/HA trend signal
agrees with the trend_ali slope filter but the ravand (M18+H1
Heikin-Ashi) OPPOSES. Historical ablation (V123_COMPONENT_JOURNAL.md)
showed this cohort has negative expectancy and removing it added
+$22,541 net over the 17-month window while cutting DD. TierBMult=0.0
is a permanent structural rule (M1 policy), not a stress knob. Do not
raise it above 0.


Quarterly 75/25 rule (operational)
----------------------------------
  * At end of each 90-day period (measured from EA attach time, not
    calendar), if the period P&L is positive:
        - Withdraw 75% of that profit TO BANK (you manually move funds
          from broker to bank when the position is flat).
        - Retain 25% in working capital for compounding.
    If period P&L is negative: no withdrawal; losses carry forward to
    the next period (the EA continues sizing off reduced capital).
  * Circuit breaker: if working capital drops below 80% of initial
    ($800 on a $1000 start), the EA HALTS new entries entirely until
    you reinitialize it (this never tripped in 17 months of WORST
    backtest, but it is a hard safety gate).
  * The 90-day period is a FIXED 30*3 = 90 days, not a calendar quarter.
  * The L3 virtual ledger does this automatically for verification.
  * On L1, you will see "*** MANUAL ACTION: withdraw $X to bank when
    flat ***" in the Event log at each period boundary.


Compounding formula (must match Python money_management.py)
-----------------------------------------------------------
    risk_per_trade  = tracked_cash × 0.016 × tier_mult
    lots            = risk_per_trade / (StopDistance × ContractSizeOz)
    where tier_mult = 2.0 for Tier A, 0.0 for Tier B (blocked), 1.0 for Tier C
    StopDistance    = $16
    ContractSizeOz  = 100
    Min lot         = 0.01, lot step 0.01, max from InpMaxLotSize.


Magic numbers (to distinguish versions in the same terminal)
------------------------------------------------------------
  V1.2.2 L1 = 260814
  V1.2.3 L1 = 260815
  V1.2.3 L2 (future real micro) = 260816


Supporting reports (in /home/user/quantforge/reports/)
------------------------------------------------------
  V123_PROJECT_AUDIT_FINAL.md  -- final backtest numbers for 24 configs
  V123_PROJECT_STRESS_GRID.csv -- stress grid CSV
  V123_COMPONENT_JOURNAL.md    -- 38-component catalog, ablation values
  COMPOUNDING_RESEARCH_LOG.md  -- compounding gates, Kelly, quarterly chain
  STRATEGY_ARCHETYPES_REFERENCE.md -- 10 archetypes, compounding matrix
