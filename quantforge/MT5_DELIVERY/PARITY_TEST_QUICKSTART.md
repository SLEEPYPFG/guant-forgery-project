# V1.2.3 MT5 Parity Test — Quickstart

This is the mechanical gate. Do this BEFORE attaching L1/L3 to any live or demo chart. If the parity gate fails, stop and report the output — do NOT proceed.

Time required: ~10 minutes for the Strategy Tester run (17 months of M5 on "Every tick" model).

## Step 1 — Copy files

Copy these four files into `<MT5 Data Folder>/MQL5/Experts/QuantForge/` (create the `QuantForge` subfolder if it doesn't exist):

```
QF_V1_2_3_Conviction.mqh
QF_Triple_SR_V1_2_3_Level1_DemoTrading.mq5
QF_Triple_SR_V1_2_3_Level3_RealReadOnly.mq5
QF_Triple_SR_V1_2_3_StrategyTester.mq5
```

(The `.mqh` must sit in the same folder as the `.mq5` files.)

## Step 2 — Compile

1. Open MetaEditor (F4 in MT5).
2. Open each `.mq5` file and press **F7** (Compile).
3. Expected: **0 errors, 0 warnings** on every file.
4. If any error: copy the full error line and report it — do NOT proceed.

## Step 3 — Run Strategy Tester (BASE scenario)

1. Open Strategy Tester (Ctrl+R in MT5).
2. EA: `QF_Triple_SR_V1_2_3_StrategyTester.ex5`
3. Symbol: `XAUUSD_o` (your LiteFinance gold symbol — use whatever has M5 data back to Jan 2025)
4. Timeframe: `M5`
5. Model: **Every tick** (required — "Open prices only" will give wrong PnL)
6. Date range: **2025-01-22 → 2026-06-23 EXACTLY**. Do NOT extend to today.
   The golden reference is frozen at 100,022 bars ending 2026.06.23 04:10 and the
   gate tolerance is `trades_max_delta: 0`, so any extra days force an automatic
   FAIL that tells you nothing. Sanity check before running the gate:
   `Summary.txt` must report **trades = 997** (BASE) / **1005** (WORST).
7. Inputs: leave **InpScenario=BASE** (default), everything else default.
8. Press **Start**. Wait for the backtest to finish.

## Step 4 — Locate the output files

When the tester finishes, MT5 writes output to:

```
<MT5 Data Folder>/Tester/files/QF_V123_ST_BASE/
   Ledger.csv
   Periods.csv
   Equity.csv
   Summary.txt
```

(You can reach the folder quickly from MT5: File → Open Data Folder → `Tester/files/QF_V123_ST_BASE/`.)

If you attach the EA to a live/demo chart instead, the output goes to:
```
<MT5 Data Folder>/MQL5/Files/QF_V123_ST_BASE/
```

## Step 5 — Copy to the uploads folder

Create the directory (on the machine where you run the parity script):

```
<quantforge>/uploads/parity_run/BASE/
```

Copy **Ledger.csv** and **Summary.txt** into that folder. (Periods.csv and Equity.csv are optional; the gate checks ledger + summary.)

## Step 6 — Run the parity gate

On your dev machine with the quantforge project:

```bash
cd /path/to/quantforge
python scripts/parity/compare_parity.py --scenario BASE
```

Expected output ends with:

```
============================================================
RESULT: PASS  — MT5 EA output matches Python golden within tolerance.
        Safe to proceed to shadow-week deployment.
```

If you see `RESULT: FAIL` — copy the full output back to me. Do NOT attach L1/L3 to any chart until FAIL is resolved.

## Step 7 (optional but recommended) — Run WORST scenario

Repeat steps 3–6 with `InpScenario=WORST` in the Strategy Tester inputs. Place files in `uploads/parity_run/WORST/` and run:

```bash
python scripts/parity/compare_parity.py --scenario WORST
```

WORST is harder to hit exactly (slippage+spread edge cases) so tolerances are slightly looser. If BASE passes but WORST fails by a small margin, note the numbers and we'll decide.

## What PASS means

- The MT5 signal engine fires the same entries/exits as Python (997 trades expected, 643 stop / 262 stop-tie / 52 rollover / 39 time / 1 period-close).
- Tier classification matches (257 Tier-A, 740 Tier-C, 31 Tier-B blocked).
- Win rate ~51.2%, PF ~1.48, Net ~$23,155 after 75/25 WDs, intra-Q MTM DD ≤ ~20%.
- All entry/exit logic, trailing, BE lock, runner activation, rollover, max-hold, compounding, and quarterly WD are bit-aligned with the Python engine.

Only after PASS is it safe to move to:
- L3 on real account (read-only shadow, zero orders)
- L1 on demo with InpAllowTrading=false (shadow signals)
- 1 week of shadow, then L1 demo-live with InpAllowTrading=true
