# QF Triple SR V1.3.0-RC1 Virtual Backfill/Monitor — Guide

**STATUS: PROPOSED RESEARCH CANDIDATE. NOT FOR LIVE OR DEMO ORDERS YET.**

These two READ-ONLY scripts mirror the V1.2.2 VirtualBackfill/VirtualExecutionMonitor pattern, so you can run them in MT5 exactly the way you did V1.2.2 and export the CSVs. Python side will reconcile to bit-parity (`core/canonical_runs.run_triple_v1_3_rc1`).

## Files

| File | Type | Purpose |
|---|---|---|
| `QF_Triple_SR_V1_3_VirtualBackfill.mq5` | **Script** (drag on chart, runs once) | Rebuild virtual ledger over historical date range → writes CSV |
| `QF_Triple_SR_V1_3_VirtualExecutionMonitor.mq5` | **Indicator/EA** (attach to M5 chart, runs live) | Writes virtual ledger as bars close → CSV |

Both write to `MQL5/Files/QF_Triple_SR_V1_3_VirtualBackfill.csv` (or `...Monitor.csv`).

## Parameters (defaults match Python V1.3 RC1)

| Input | Default | Meaning |
|---|---|---|
| InpStopDistance | **12.0** | SL points (was 16 in V1.2.2) |
| InpActivationDistance | **12.0** | Runner activation points (was 16) |
| InpRunnerLock | 1.0 | Points locked after runner fires |
| InpTrailDelayBars | **12** | Bars after runner before trail (was 5) |
| InpTrailTrigger | 3.0 | Points of favorable move per step |
| InpTrailStep | 4.0 | Points the stop ratchets per trigger |
| InpMaxHoldBars | **60** | Hard time exit (5h on M5, was 72=6h) |
| InpErLength | **14** | Kaufman Efficiency Ratio lookback |
| InpErMin | **0.20** | ER threshold (block entries when ER < 0.20) |
| InpSpreadPrice | **0.22** | Spread for backfill (use real median, not 0.35 mock) |
| InpSlippagePrice | 0.03 | Adverse slippage (price) |
| InpLots | 0.01 | Virtual lot size |
| InpServerUtcOffsetHours | 3 | LiteFinance = UTC+3 |

## Step-by-step 4-week MT5 test

### Stage A — Historical parity (do this first, returns in 10 seconds)
1. Compile both MQ5 files in MetaEditor (no errors expected; they fork the V1.2.2 code verbatim with 3 additions: ER() helper, `VIRTUAL_SIGNAL_FILTERED_ER` event, and HX002 exit defaults).
2. Run **QF_Triple_SR_V1_3_VirtualBackfill.mq5** on XAUUSD_o M5 with default inputs:
   - InpFromServer = `2026.06.01 04:00` (UTC+3 server)
   - InpToServer = `0` (now) or match the existing QF_Preflight end `2026.08.11 11:05`
3. Find the CSV in MT5: `File → Open Data Folder → MQL5/Files/QF_Triple_SR_V1_3_VirtualBackfill.csv`.
4. **Upload that CSV here**. I'll run reconciliation against `core/canonical_runs.run_triple_v1_3_rc1()` and report:
   - signal count match (entry times/directions)
   - trade count match
   - per-trade PnL max diff (must be < $0.01 = 1¢)
   - exit reason distribution
5. If parity fails, fix MQ5 (or Python) before continuing.

### Stage B — Live virtual shadow (Week 1-4)
1. Attach **QF_Triple_SR_V1_3_VirtualExecutionMonitor.mq5** to XAUUSD_o M5 on DEMO (no orders will be sent — it's read-only).
2. InpCsvFile = `QF_Triple_SR_V1_3_VirtualMonitor.csv`.
3. Let it run. Every night (or whenever convenient):
   - Copy the CSV from `MQL5/Files/` to uploads/.
   - Also run **QF_MT5_PreflightDataCapture.mq5** weekly to refresh PERIOD_M5_Rates (append-only using `python3 -m core.preflight_pipeline ingest <csv>` on our side).
4. We reconcile weekly: signal parity, virtual PnL vs canonical, spread/slippage/swap drift.
5. After 4 weeks we compute WR/PF/TPM/DD on live-demo feed and decide ACCEPTED/REJECTED. Only THEN would we consider enabling the Demo Executor (with `AllowDemoOrders=true`) on a separate instance.

## Order of rollout
1. V1.3 VirtualBackfill parity (Stage A) — **this is what I need from you first**.
2. Fix any parity gaps.
3. V1.3 VirtualExecutionMonitor live shadow (Stage B).
4. Only after 4 weeks of clean parity + meeting gates: consider DemoExecutor (AllowDemoOrders=true).

## Expected results (Python canonical pre-computed)
On QF_Preflight_PERIOD_M5_Rates.csv (Jun 1 → Aug 11 2026, real spread median 22pt):
- 137 trades, WR 55.5%, PF 1.91, net 88.1%, DD 12.4%, TPM 58
- Exit reasons expected: stop ~95, stop_tie ~37, rollover_flat ~2, time ~3
- ER filter blocks ~25% of raw entries (the choppiest ones)

Your CSV should match these within 1 trade / 0.1% PnL after the run.
