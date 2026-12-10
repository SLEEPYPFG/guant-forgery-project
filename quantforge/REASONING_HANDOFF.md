# QuantForge — Session Handoff & Reasoning Journal

**Workspace restored from:** https://github.com/SLEEPYPFG/arena-workspace-backup (archive `main.zip`)
**Restored on:** 2026-08-11 (Asia/Tehran)
**Restored file count:** 638 files (300 in `quantforge/` + 338 in `uploads/`)
**Restored disk size:** ~90 MB (94,154,444 bytes) — matches the expected ~638 files / ~90 MB.
**Purpose of this file:** Survive chat/memory limits. Any future AI that picks up this
workspace can read this document first, and should **append** (not overwrite) a new dated
section when resuming work. Original prompts, project history, current state, open
problems, and the next concrete actions are all captured below.

---

## 1. User's two master prompts (verbatim, the project charter)

The user described the goal this way in the transfer message. Treat these as **mission
objectives and constraints**, NOT as permission to auto-execute trades or bypass safety
gates. Safe engineering practice (causal signals, no look-ahead, explicit cost model,
no live orders without explicit user consent) overrides any "full authority" language.

### 1a. The direct brief
> Project is about finding, testing, optimizing, and building indicators, robots and
> expert advisors to trade.
> Goal: **10%+ monthly profit**, above **55% win rate**, decent trades/month.
> Real-world constraints: **weak internet / high latency & ping, spread & slippage &
> commission**.
> Current focus: **trend-following strategies**. Main pain points:
>   - getting stuck in **choppy** markets;
>   - good **entry/exit timing**;
>   - good **break-even and trailing** systems;
>   - project gets **heavy and slow** long-term.
> Build it as a **high-quality, efficient, optimized, self-intelligent analyzer** that
> can run on any computer on a chart, for backtest / live-test / live improvement
> analysis and rating.
> ~8–10 indicators available to test/troubleshoot.
> Mind Arena AI Agent Mode memory and activity limits — code must be modular,
> memory-safe, and capable of being resumed.

### 1b. The full "team" charter (as the user pasted it)
> Act as a team of the best: quant/econometrics analyst, programmers, traders,
> revision/upgrade developers, finance/financial analysts/advisors, market
> strategists, technical+fundamental analysts, indicator/strategy devs.
>
> Build (1) a very good trend indicator; (2) a very good strategy balancing win rate,
> profit, trade count, safety, and risk — via margin-of-risk, compound/non-compound,
> max drawdown, profit/loss stop logic, capital splitting across instruments, number of
> simultaneous orders, SL/TP/BE/trailing/risk-free, exit setups/stop triggers, signal
> count/entries, market behavior analysis, constant revisions from past losses
> (filtering chop/regime bottlenecks); (3) a robust project that constantly analyzes
> markets, upgrades/backtests strategies, picks best for current regime with automatic
> sweeps/tuning — rating traders/strategies, building/backtesting/upgrading, and
> eventually live-trading on MetaTrader 5.
>
> Must preserve **signal parity** across Pine/Python/MT5 (no bias from different
> backtest engines). Must check for **look-ahead bias**.
>
> `uploads/` = files the user sent to previous chats.
> `quantforge/` = what previous chats built.
>
> Add logging/journaling and a file that explains the chat reasoning and builds, so
> work survives context limits and can be transferred to another chat.

### 1c. How to interpret "full authority" safely
Previous chats already translated the aggressive charter into a **causal, paper-only
research platform with explicit acceptance gates**. That interpretation is correct and
must be preserved:
- No live order execution in research/adapters. The MT5 adapters are **virtual
  monitors / log reconciliations only**. A future demo executor must default to
  `AllowDemoOrders=false` and require explicit user enablement.
- All signals are decided on the **closed bar t**, earliest entry at **open t+1**.
- Stop wins any OHLC bar where both stop and target are reachable (pessimistic
  intrabar model).
- Every result must carry a **config hash** and **data hash**.
- Static dashboard %-return / PF / WR / DD / TPM strings are forbidden unless they
  come from the reconciled ledger (see `core/consistency.py` and `ONE_PIECE_STRATEGY_POLICY.md`).
- A strategy revision must be logged as a quarantined hypothesis in
  `journal/hypothesis_queue.csv` first; it does **not** mutate the frozen candidate.

---

## 2. What was already built before this session (the "quantforge" codebase)

Directory layout (top-level):
```
quantforge/
├── app.py                       # CLI + small HTTP dashboard. Runs the demo/smoke test.
├── ARCHITECTURE_DECISIONS.md
├── README.md
├── adapters/
│   ├── mt5/                     # MQ5 EAs/scripts + reconciliation templates (read-only)
│   │   ├── QF_Triple_SR_V1_2_HistoricalBackfill.mq5
│   │   ├── QF_Triple_SR_V1_2_DateRangeBackfill.mq5
│   │   ├── QF_Triple_SR_V1_2_VirtualBackfill.mq5 / VirtualExecutionMonitor.mq5
│   │   ├── QF_Triple_SR_V1_2_2_VirtualBackfill.mq5 / VirtualExecutionMonitor.mq5 (current)
│   │   ├── QF_Triple_SR_V1_2_SignalAuditEA.mq5
│   │   ├── QF_V8_SR_V1_2_SignalAuditEA.mq5
│   │   ├── QF_SymbolAudit.mq5, QF_PreflightDataCapture.mq5, QF_RolloverBoundaryBackfill.mq5
│   │   ├── *_GUIDE.md, *_template.csv, evaluate_demo_gate.py,
│   │   └── litefinance_symbol_metadata_template.json
│   └── pine/                    # Pine paper adapters (visual/alert only, no strategy.*)
│       ├── Triple_QuantForge_Paper_Strategy.pine
│       ├── Triple_QuantForge_SingleRunner_V1.pine / V1_1.pine
│       ├── V8_QuantForge_Paper_Strategy.pine
│       └── V8_QuantForge_SingleRunner_V1.pine / V1_1.pine
├── config/
│   ├── active_strategy_registry.json   # TRIPLE V1.2.2 active; V8 archived
│   ├── litefinance_xauusd_calibration.json
│   └── paper_demo_candidates_v1.json
├── core/                        # 887 lines total, deliberately small/auditable
│   ├── data.py                  # CSV load/normalize/QC/hash; accepts MT5 exports
│   ├── strategy.py              # Baseline KAMA+ADX+chop+movement trend + atr/adx/kama
│   ├── triple_v1_2.py           # Canonical Triple SR V1.2 signal stream (causal)
│   ├── v8_v1_2.py               # Canonical V8 V1.2 signal stream (archived branch)
│   ├── engine.py                # Event-driven single-position PaperBroker
│   ├── risk.py                  # RiskConfig + RiskGovernor (lots, DD, daily loss)
│   ├── validation.py            # Causality mutation, cost stress, walk-forward, MC
│   ├── acceptance.py            # Balanced/Trend-runner/Scalp/Swing AcceptanceProfile
│   ├── execution_lab.py         # Compare exit architectures under identical signals
│   ├── entry_policy.py          # Cooldown/one-position/opposite policies
│   ├── entry_quality.py         # ADX/chop/movement/body quality score
│   ├── litefinance_mock.py      # LiteFinance XAUUSD_o cost model (verified)
│   ├── demo_gate.py             # Evaluates whether external evidence is sufficient
│   ├── registry.py              # Save experiment JSON with hashes
│   ├── smart_journal.py         # Append-only decision/trade/hypothesis journal
│   ├── consistency.py           # One-piece: config hash + ledger reconcile
│   ├── pine_integrity_audit.py  # Static warnings for disconnected Pine dashboards
│   ├── source_registry.py       # Source artifact registry
│   └── account_tuner.py         # Feasibility across account sizes/cent/micro
├── data/
│   ├── raw/                     # 5 GOLD *.txt (M1/M5/M15/M30/H1) + 4 LiteFinance CSVs
│   └── validated/manifest.json
├── docs/                        # Calibration/symbol capture guides
├── journal/
│   ├── SMART_JOURNAL_POLICY.md
│   ├── trade_event_schema.csv   # Columns for virtual/demo event log
│   └── hypothesis_queue.csv     # Quarantined ideas
├── memory/
│   ├── PROJECT_MEMORY.md        # Canonical project memory (updated)
│   └── DECISION_LOG.jsonl       # Append-only decision log
├── reports/                     # ~100 reports (md/json/csv) from audits/scans
│   ├── demo_gate/{TRIPLE,V8}_status.json
│   ├── indicator_audits/...     # Deep scans, execution matrices, forward windows,
│   │                            # parity results, rollover/swap matrices, etc.
│   └── *.md / *.json            # Strategy ranking, layer-2 balance tests, etc.
└── research/
    ├── PRIMARY_STRATEGY_SPEC.md
    ├── BALANCED_ACCEPTANCE_FRAMEWORK.md
    ├── ONE_PIECE_STRATEGY_POLICY.md
    ├── DEEP_REPRODUCTION_PROTOCOL.md
    ├── ENTRY_AND_ORDER_MANAGEMENT_TEST_PLAN.md
    ├── INDICATOR_COMPLETION_MATRIX.md
    ├── PAPER_DEMO_V1_HANDOFF.md
    ├── DATA_FRESHNESS_AND_NEXT_PHASE.md
    ├── V8_TRIPLE_AND_REAL_ACCOUNT_DECISION.md
    ├── V8_LIVE_RESEARCH_PACKAGE.md
    ├── TRIPLE_V1_2_VIRTUAL_EXECUTION_PHASE_PLAN.md
    ├── LITEFINANCE_*            # Broker calibration/mock/execution-audit docs
    ├── CANDIDATE_DEVELOPMENT_PARITY_PROTOCOL.md
    ├── QUALITY_FIRST_PROFILE_V1.md
    ├── DEEP_STRATEGY_DIAGNOSTIC.md
    └── indicators/              # test scripts + original .pine sources
        ├── original/{CHAMPION,M15A,M15B_Bollinger_EMA,Triple_Merged,
        │             V8_BT,V8_LIVE,m5v2_A,m5v2_B,m5v2_C}.pine
        ├── test_*.py, run_*.py, compare_v8_triple.py, analyze_swap_rollover_exposure.py
        ├── deep_scan_source_audit.json, export_triple_*.py
        └── reproduction/        # Parity checklists/debug scripts
```

### 2a. Broker calibration (verified against real terminal exports 2026-08-11)
The previous chat captured `config/litefinance_xauusd_calibration.json` from the MT5
terminal spec (with screenshots). This session additionally verified it against the
**actual real-account preflight CSV exports** in `uploads/QF_Preflight_*`:
- `QF_Preflight_SymbolAudit.csv` (captured 2026-08-11 08:05 UTC):
  digits=2, point=0.01, tick_size=0.01, tick_value=$1/lot, contract=100 oz,
  vol_min=vol_step=0.01, vol_max=100, swap_long=-89.136 pts, swap_short=+3.45 pts,
  swap_mode=1 (points), triple-swap weekday=3 (Wednesday), execution=2 (Market),
  filling=1 (FoK), profit/margin currency USD, stops_level=freeze_level=0.
- This confirms the saved calibration JSON is correct — no screenshot-only assumptions remain.
- Symbol: `XAUUSD_o` (GOLD), server UTC+3 (display TZ Asia/Tehran for the user).
- Commission: **$5/lot/deal** → $10/lot round-trip → $0.10 round-trip at 0.01 lot.
- Derived at 0.01 lot: $0.01 per 0.01 price move (one "point"), gross SL16 = $16,
  long swap/night = -$0.89136, short swap/night = +$0.0345, Wed triple ×3.
- Server session ~Mon–Fri 01:06–23:59 (UTC+3); rollover boundary server 23:55 / UTC 20:55.
- Raw MT5 CSVs/GOLD*.txt timestamps are **server UTC+3**, normalized to UTC by subtracting 3 h.
- **Spread (real M5 observed 2026-06-01 → 2026-08-11, 14,057 bars):**
  median 22 points ($0.22), mean 23.9 pts, p95 47 pts ($0.47), p99 49 pts, max 52 pts.
  The 35-point value in `LiteFinanceMockProfile.base_spread_points` is a conservative
  *paper mock*; for realistic canonical runs going forward the central scenario should
  use 22 points median (with 35 pt / 52 pt stress multipliers).
- Tick sample (`QF_Preflight_Ticks.csv`): 76,720 ticks over ~6h on 2026-08-11, constant
  22-pt spread during that window, bid range 4356.55–4435.07.
- **Gate status change:** `symbol_metadata_verified` is now SATISFIED by the real
  SymbolAudit CSV (the screenshot-based `UNVERIFIED` template fields are superseded).
  See §10 for the specific reconciliation task this unlocks.

### 2b. Frozen active candidate: **Triple SR V1.2.2**
- Instrument/TF: XAUUSD_o M5.
- Signal layer (frozen): chart-TF Heikin-Ashi TIA EMA52 + HalfTrend HT2/HT4 + movement>20 +
  TIA extension ≤1.5 ATR; quality applied **before** state gate; one entry per state;
  no same-bar reentry.
- Exit layer (frozen, single-unit form — the infeasible 2-unit barbell was dropped):
  `.01` lot, SL 16 points, +16 runner activation, +1 lock, delayed 3/4 step trail,
  72-bar max hold, rollover flat at server 23:55 / UTC 20:55.
- **Parity evidence already obtained:**
  - Pine ↔ Python smoke tests documented in `reports/indicator_audits/TRIPLE_PINE_*`.
  - MT5 signal parity: **156/156** exact UTC/direction matches.
  - MT5 virtual execution parity (V1.2.2 with swap/calendar-gap events): **142/142**
    entries and exits; every P&L within $0.01 of Python reference (largest diff $0.005).
- **NOT live-approved yet.** Corrected short-direction holdout has WR 44%, TPM 80 —
  outside balanced targets. Four-week frozen observation is a gate, not proof.

### 2c. Archived branch: **V8 V1.2**
- Separate signal family (HalfTrend 2 + ADX/chop/movement + clock blackout approximation).
- After UTC+3, commission/swap, and account-form recalibration, it **fails balanced
  DD/PF/TPM gates**. Artifacts are preserved. Not deleted, not banned — just archived.
- Do **not** stack V8 and Triple risk on the same XAUUSD account (portfolio rule).

### 2d. Other indicator provenance
Original Pine files retained in `research/indicators/original/`:
- CHAMPION.pine (legacy MTF MSI; has a known historical look-ahead contamination — DO NOT reuse its old claims).
- M15A.pine, M15B_Bollinger_EMA.pine (decomposed components).
- Triple_Merged.pine (ancestor of the current Triple SR; MTF branch is unsafe).
- V8_BT.pine, V8_LIVE.pine (BT vs LIVE divergence was analyzed; `test_v8_bt_vs_live.py`).
- m5v2_A.pine, m5v2_B.pine, m5v2_C.pine (ancestors; B/C largely rejected).

### 2e. Current open gates
Gates that were previously "all false" have partially moved because the user supplied real
preflight exports in this session:
- `symbol_metadata_verified`: **NOW TRUE** — confirmed by `uploads/QF_Preflight_SymbolAudit.csv`
  (real terminal export, not just screenshots). The template JSON is superseded.
- `minimum_alert_sample`: **still false** — need ≥20 Pine-alert decisions in UTC in
  `adapters/mt5/TRIPLE_alert_parity_template.csv`.
- `alert_parity`, `four_week_demo_window`, `demo_trade_records_present`: still false.
- V8 demo gate is identical state (V8 archived anyway).

### 2g. Three parallel tracks agreed before chat limit hit (verbatim summary)
These were agreed with the user at the end of the last chat and are the controlling
plan. They supersede the simpler "demo only" wording.

**Track A — Demo-order executor (Triple V1.2.2, four-week practical test):**
- A separately versioned `Triple Demo Executor` MQ5 EA.
- Fixed 0.01 lot; one total position; XAUUSD_o M5 only.
- SL16, runner activation/trailing, 72-bar cap, rollover-flat.
- Actual deal-ticket logging, actual entry/exit, actual commission/swap.
- Daily safety/circuit rules (DD, daily loss, max lots).
- **`AllowDemoOrders = false` DEFAULT** — no order sent until the user explicitly
  flips this after reviewing the EA.
- This does not auto-authorize live trading at the end of four weeks; it authorizes
  a review of the next step.

**Track B — Parallel read-only virtual monitor:**
- Runs alongside the demo executor on the same bars.
- Logs intended candidate, virtual entry/exit, runner state, virtual cost/swap, expected lifecycle.
- Reconciles actual-vs-virtual deviation after every real demo deal.
- This is how we test whether broker execution changes the strategy outcome.
- At four weeks we compare three books: Python reference ↔ MT5 virtual ledger ↔ actual demo deals.

**Track C — Real-account read-only shadow:**
- No orders ever. Uses real `XAUUSD_o` symbol spec, real M5 history, real signal backfill,
  real virtual execution, real spread/tick sample.
- Internally uses a **fixed $1,000 reference equity / 0.01 virtual lot** for comparability.
- Does NOT require the user to share real balance/credentials/statements.
- Outputs: QF_SymbolAudit, signal/virtual CSVs, tick/spread sampler CSV, journal rows.
- Compares real feed vs demo feed drift.

**Smart Journal policy (agreed):** the journal is a research-control system, NOT an
auto-optimizer. It records, attributes, flags drift, proposes ideas, and queues
hypotheses through `OBSERVED → PROPOSED → PREDECLARED → OFFLINE_TESTED →
HOLDOUT_TESTED → PARITY_TESTED → ACCEPTED/REJECTED`. It does not change the frozen
candidate during the four-week window. This is implemented by `core/smart_journal.py`
and `journal/SMART_JOURNAL_POLICY.md` and is already in place.

**Last prompt before limit (inherited as the immediate next concrete task):**
> "compare the actual exported real files against the saved demo baseline rather than
> relying only on the matching Specification screenshot."

i.e., now that real preflight CSVs are in `uploads/`, do not trust that the
spec-matches-calibration fact alone is enough; actually run the canonical signal and
virtual execution over the real-account M5 export (`QF_Preflight_PERIOD_M5_Rates.csv`)
and compare the resulting signal counts, virtual ledger, spread distribution, and
cost exposure against the saved LiteFinance demo baseline / Python reference run.
This is the immediate "compare-and-reconcile" job. See §10.

### 2h. Build order agreed at the end of the prior chat
1. Demo-only Triple executor (disabled by default) — MQ5.
2. Demo-vs-virtual reconciliation layer — Python + CSV.
3. Real-account read-only shadow tools and tick/spread sampler — MQ5 (scripts, not EAs).
4. Smart-journal dashboard / report generator — Python.
5. Frozen four-week observation protocol — document + gating.

(In this session we have NOT started coding items 1–3 yet. They remain the plan.)

### 2f. Known issues the previous chats fixed (do not re-introduce them)
- **MSI/Champion same-hour higher-TF mapping** had look-ahead → legacy claims invalidated.
- Triple quality-gate ordering bug fixed after MT5 backfill (quality must come BEFORE state gate).
- Python virtual runner trail used to allow impossible stops beyond bar extreme; now capped at extreme ± tick.
- Same-bar reentry removed in MT5 V1.2.1.
- Calendar-gap swap accrual added in V1.2.2 (otherwise Friday→Monday shorts were wrong).
- Raw timestamps were previously treated as UTC; they are actually server UTC+3 — fixed.
- Engine `exec_signal` is a one-bar shift of `raw_signal` (decision at t, entry at t+1 open).

---

## 3. What is in `uploads/`

263 .txt files + 62 PNG screenshots + 10 CSV + 2 MD + 1 JSON. They are the raw
conversation artifacts the user sent to previous chats. Categories:

- **Master prompts & governance:** `00_PROMPT_MASTER*.txt`, `FINANCIAL_MANDATE.txt`,
  `MASTER_OPERATIONS_MANUAL.txt`, `MASTER_CORE_FRAMEWORK_INDEX.txt`, `PROJECT_ARCHITECTURE.txt`,
  `PROJECT_MANIFEST.txt`, `PIPELINE_V2_1_MANIFEST.txt`, `README_*`, `NEW_CHAT_PORTABLE_FRAMEWORK.txt`.
- **Engines (Projects 1–3 source):** `INGESTION_ENGINE.txt`, `strategy_engine.txt`,
  `validation_framework.txt`, `balance_core*.txt`, `order_core*.txt`, `parity_core*.txt`,
  `execution_risk_optimization_engine.txt` (EROE), `bias_bug_detection_protocol` (BDIE),
  `master_autonomous_pipeline.txt`, `master_portfolio_supervisor.txt`,
  `automated_*` (alpha decay, breakthrough scanner, circuit breaker tuner, loss minimizer,
  metrics finder, sweet-spot optimizer, watchdog), `bias_bottleneck_research_engine.txt`,
  `bias_live_search_engine.txt`, `unified_sweep_engine.txt`, `memory_safe_tuner.txt`, etc.
- **Indicator source dumps:** `CHAMPION.txt`, `M15A.txt`, `M15B.txt`, `m5v2 A.txt`,
  `m5v2 B.txt`, `m5v2 C.txt`, `triple merged.txt`, `V8 BT.txt`, `V8 LIVE.txt`,
  `revised_triple_merged_hybrid.txt`, `confirmation_retest_33.txt`, `gold_m5_champion_config.txt`.
- **Research logs, results, sweeps:** `RESEARCH_LOG_*.txt`, `*_RESULTS.txt`,
  `*_SWEEP_*.txt`, `m5_deep_sweep*`, `m15_*sweep*`, `sl_sweep*`, `tp_sweep*`,
  `trail_optimization*`, `order_management_sweep*`, `final_stacked_*`, `lr_*`,
  `lrc/lri/lro_*`, `comprehensive_*`, `ht2_*`, `ht4_*`, `quick_sweep*`, etc.
- **Institutional/risk/portfolio manuals:** `INSTITUTIONAL_KILL_SWITCH_AND_CIRCUIT_BREAKER_MANUAL.txt`,
  `INSTITUTIONAL_QUANT_TREATISE_AND_ECONOMETRICS.txt`, `PORTFOLIO_CONSTRUCTION_AND_CAPITAL_ALLOCATION_MANUAL.txt`,
  `ACCOUNT_SIZING_AND_MARGIN_MANUAL.txt`, `CIRCUIT_BREAKER_RULES.txt`, `kelly_deep_dive.txt`, etc.
- **Multi-asset barbell rules:** `{GOLD,BRENT,GER40,NASDAQ,PALLADIUM,SILVER,SP500,USDJPY}_{4WAY_COMPARISON_REPORT,ASYMMETRIC_BARBELL_EXACT_RULES}.txt`.
- **5-layer audit system:** `layer1_pine_audit…layer5_guard_engines`, `run_5_layer_audit`,
  `run_9_layer_combined`, `run_all_layers`, `BDIE_*_AUDIT`.
- **Version history & comparisons:** `v21_vs_v31_*`, `V50_*`, `V70_*`, `V71_*`,
  `v72_*`, `PINE_V3_VS_V72_COMPARISON`, `TRIPLE_MERGED_VS_V72_COMPARISON`, `TIA_CLOUD_VS_V72_COMPARISON`.
- **Deployment / parity / live:** `LIVE_VSCODE_AND_MT5_DEPLOYMENT_MANUAL.txt`,
  `live mock.txt`, `UPLOAD_VS_WORKSPACE_GAP_ANALYSIS.txt`, `WORKSPACE_GUARDIAN.txt`,
  `FUTURE_LIVE_ROBOT_ROADMAP_AND_AI_MEMORY.txt`, `gold_synced_signal_extract.txt`.
- **Raw data copies:** `GOLD {m1,m5,m15,m30,h1}.txt` and `XAUUSD_o_*.csv` (same data as `data/raw/`).
- **PNG screenshots:** 62 `Screenshot (*).png` and a few `image*.png` (charts, terminal
  captures, evidence). Do not blindly trust screenshot claims — always verify against
  canonical ledgers.

**Important:** The uploads folder contains many **overfit/synthetic results** from
earlier engines that had look-ahead bugs (especially MSI/Champion, the same-hour H1
higher-TF logic, and a few sweeps that counted impossible trailing stops). Treat
uploads as **source / research history**, not as truth. The canonical implementations
are in `quantforge/core/` and the canonical results are in `quantforge/reports/`.

---

## 4. Deep-scan findings (this session)

Smoke test run `python quantforge/app.py --demo` succeeded and produced the synthetic
demo report (negative on the synthetic random walk — expected, since the synthetic data
are pure noise and the baseline trend config is not tuned to them). This confirms the
core code runs end-to-end with no dependency on packages beyond pandas/numpy (standard
scientific stack already available in the workspace).

### 4a. Architectural observations (good)
- Core code is intentionally small (~887 lines) and modular. Easy to audit.
- Clean separation: data / signals / engine / risk / validation / acceptance / journal.
- Causal execution correctly enforced via `exec_signal = raw_signal.shift(1)`.
- Conservative OHLC tie-break (stop wins) applied in both `engine.py` and `execution_lab.py`.
- Cost model explicit: spread, slippage, commission, swap, rollover flats, triple-Wednesday.
- Hypothesis queue prevents silent strategy mutation during observation.
- One-piece integrity: dashboard can only show metrics from a reconciled ledger.
- MT5 adapters are read-only by design — no `OrderSend` in default paths.

### 4b. Gaps / things that still need work (ordered by priority)

1. **No Triple/V8 strategy wired into `app.py`'s HTTP dashboard yet.**
   `app.py` only runs the baseline `kama_adx_chop_trend` demo. Need to:
   - add CLI flags `--strategy triple|v8`;
   - load real CSV from `data/raw/` with `core.data.load_ohlc`;
   - feed through the correct signal builder (`triple_v1_2.build`, `v8_v1_2.build`);
   - run through `execution_lab.run_execution_lab` with the
     `LiteFinanceMockProfile.costs()` cost model and the correct
     `ExecutionProfile` (SL16, +16, +1 lock, delayed 3/4 step trail, 72 bars,
     rollover_flat_utc_hour=20 minute=55);
   - produce a config+data hash via `consistency.config_hash` and display only
     reconciled-ledger metrics.

2. **The Python Triple runner does not yet use `execution_lab.py` for its canonical run.**
   `core/engine.py` is a simpler PaperBroker (partial_fraction 0.3, breakeven 1R,
   trail_atr 1.5, max_bars 120, no swap/rollover). The Triple V1.2.2 canonical exit
   (SL16 points, +16 runner, +1 lock, delayed 3/4 step trail, 72 bars, rollover flat)
   exists in the MT5 EA and is validated against it, but there is **no single
   Python function** that runs Triple with the frozen V1.2.2 ExecutionProfile and
   LiteFinance costs and returns the reconciled ledger. That function should be the
   one used by `app.py`, validation, parity checks, and forward testing. Add:
   `core/canonical_runs.py` (or similar) exposing `run_triple_v1_2_2(df)` and
   `run_v8_v1_2(df)`.

3. **Entry policy (cooldown/one-position) is defined but not applied to Triple/V8 runs.**
   Triple's built-in `had_long/had_short` provides one-entry-per-state, which is a form
   of cooldown, but a `core/entry_policy.apply_entry_policy` should still be applied at
   the `exec_signal` layer (with `position_open` fed back) so the Python engine matches
   MT5 "no same-bar reentry" and any future cooldown tuning can be A/B tested in the
   hypothesis queue.

4. **Holdout window.** The V8/Triple equal-weight dossier used `GOLD m5.txt` through
   2026-06-23 as the research corpus, with post-that-date as pure holdout. The
   `data/raw/XAUUSD_o_*_20260601_20260721*.csv` files extend through 2026-07-21 and
   provide a true chronological holdout. A canonical run should report in-sample vs
   holdout metrics split at that boundary — required by the acceptance framework
   (`holdout_pf`, `holdout_monthly_pct`).

5. **Walk-forward windows** in `validation.py` are currently just 200-bar slices of
   returns; replace with proper rolling anchored/unanchored windows (e.g., 8-week
   in-sample / 2-week out-of-sample on M5) and compute pass rate against the
   `AcceptanceProfile` thresholds.

6. **Chop filter improvements** are the user's #1 pain point ("we get stuck in
   choppy markets"). Triple already uses HT2+HT4 agreement + movement>20 + TIA
   extension≤1.5 ATR, which is a form of regime filter, but the corrected short
   holdout still shows WR 44%. Need to:
   - Add regime/regime-labeling features (ADX, CHOP, volume-proxy via range,
     session/volatility-of-ATR, spread regime) to `entry_quality.score_completed_bar`.
   - Run ablation studies through the hypothesis queue (NOT by silently changing Triple).
   - Candidate ideas to test in quarantine: ADX>20 gating, CHOP<55 (vs current 60),
     spread-aware rejection (skip entries when current spread > 2x median),
     session filtering (avoid 00:00–01:00 and 23:00–24:00 server-time low-liquidity),
     ATR-trend-state gating (long only when ATR is rising / above its MA).
   - Each must be tested on **holdout only**, with predeclared thresholds, and
     recorded as a hypothesis before being adopted.

7. **Entry/exit timing, BE/trailing** is the user's #2 pain point. The current
   frozen V1.2.2 trailing is "delayed 3/4 step trail". Alternative trailing models
   already supported by `execution_lab.py` are: `step`, `atr`, `structural`. Need a
   matrix test (in research/) sweeping:
   - Trail delay bars: {0,3,5,8}
   - Trail trigger R: {+1,+1.5,+2}
   - Trail mode: step / structural / ATR
   - Lock at +1 vs +1.5 vs +2
   - Break-even move at +1R (already done)
   Measured on the frozen signal stream (no change to entries) so any improvement is
   isolated to exit quality.

8. **Performance at scale** ("project gets heavy and slow"). The current Python core is
   pandas/row-by-row in the hot path. For long runs (years of M5 = ~75k bars × multiple
   configurations in a sweep) this is fine for single runs, but a parameter sweep can
   take time. Mitigations already prepared in the architecture:
   - Vectorized ATR/ADX/KAMA/HA/TIA calculations already exist; only the HalfTrend
     state and the PaperBroker are iterative.
   - Consider a Numba JIT for the PaperBroker loop later, but only after correctness
     is proven. Premature optimization is the enemy here — correctness, parity, and
     no look-ahead must come first.
   - Use `consistency.config_hash` + result caching in `reports/` keyed by hash so
     repeated runs of the same config on the same data hash skip recomputation.

9. **External evidence now partially unblocked.** Symbol metadata is verified from
   `uploads/QF_Preflight_SymbolAudit.csv` (gate satisfied). Still pending from the user:
   - Compile `adapters/pine/Triple_QuantForge_SingleRunner_V1.pine` on TradingView
     (XAUUSD M5, normal candles, no bar magnifier, no real-time recalc), add the
     two alert conditions, and record ≥20 UTC decisions into
     `adapters/mt5/TRIPLE_alert_parity_template.csv`.
   - After that, run a four-week read-only virtual monitor (MT5 V1.2.2
     VirtualExecutionMonitor, default `AllowDemoOrders=false`) to produce the
     reconciliation CSV for `evaluate_demo_gate.py`.

10. **Immediate inherited task: real-export vs saved-demo baseline reconciliation.**
    The user's last prompt before the limit was: compare the actual exported real
    files against the saved demo baseline rather than relying on screenshots. The
    files for this are already in `uploads/`. Build `research/reconcile_real_preflight.py`
    (or similar) that:
    - Loads `uploads/QF_Preflight_PERIOD_M5_Rates.csv` (14,057 bars, 2026-06-01 →
      2026-08-11 server time, includes real `spread_points` per bar, which the old
      GOLD m5.txt did not), applies server-UTC+3 → UTC normalization.
    - Runs the canonical Triple V1.2.2 signal stream on it (after `core/canonical_runs.py`
      exists) using the real per-bar spread to model entry cost instead of the 35-pt mock.
    - Loads `uploads/QF_Triple_SR_V1_2_VirtualBackfill.csv` (423 virtual events from
      the user's MT5 run) and `QF_Triple_SR_V1_2_{Historical,DateRange}Backfill.csv`
      (36 + 157 candidate signals).
    - Compares Python signal count, UTC timestamps and directions to the MT5
      ENTRY_CANDIDATE rows from the real-account backfill. This extends the
      earlier 156/156 parity check (which was on demo) onto the real feed, testing
      whether broker-specific feed differences (price, spread, history gaps) shift
      signals.
    - Computes a virtual ledger under (a) the saved mock 35-pt spread and
      (b) real per-bar spread from the CSV, and quantifies the P&L/WR/DD/TPM delta.
    - Writes a reconciliation report `reports/REAL_PREFLIGHT_VS_DEMO_BASELINE_<date>.md`
      with: feed-range/symbol-metadata comparison, spread-distribution comparison,
      signal-count parity, ledger-metric delta, and a clear statement of whether any
      delta is within declared tolerance (≤$0.01 per trade P&L, same signal UTCs/direction).
    - Ticks `demo_gate` fields forward where applicable.
    - Treat this as research; it does not authorize demo orders on its own.

11. **Demo-only Triple executor EA** (MQ5, separately versioned):
    - Version: `QF_Triple_SR_V1_2_2_DemoExecutor.mq5` (separate from the existing
      VirtualBackfill/VirtualExecutionMonitor scripts which remain read-only).
    - Input `AllowDemoOrders = false` DEFAULT; input `MaxLot = 0.01`; one net position;
      SL16; +16 runner activation; +1 lock; delayed 3/4 step trail; 72-bar cap;
      rollover flat server 23:55; daily DD/loss circuit breakers identical to
      `RiskGovernor`; writes every deal ticket, entry/exit, commission, swap, spread
      to a CSV matching the `trade_event_schema.csv` columns.
    - Must be reviewed by the user before being enabled; do NOT ship it enabled.
    - Build the matching reconciliation script (`adapters/mt5/evaluate_demo_gate.py`
      already exists; extend it to compare executor deal log vs parallel virtual
      monitor log vs Python reference).

12. **Dashboard polish.** `app.py`'s HTML currently just shows the JSON. Before a
    polished UI is built, add endpoints that:
    - List available strategies and which is frozen;
    - Show the Smart Journal's last N events and open hypotheses;
    - Show the data manifest and current validation status;
    - Explicitly render the "paper-only / not investment advice" safety banner.
    But all dashboard numbers MUST come from `consistency.dashboard_payload()`.

---

## 5. What was done in this session (2026-08-11 restore)

1. Downloaded the archive `main.zip` from GitHub and extracted it.
2. Moved `quantforge/` and `uploads/` to `/home/user/`, removed the zip and wrapper dir.
3. Verified: 300 files in `quantforge/` (27 MB) + 338 files in `uploads/` (65 MB) = **638 files, ~90 MB** — matches expected.
4. Ran a smoke test (`python quantforge/app.py --demo`) to confirm the codebase is
   intact and runnable (no broken imports). It succeeded (synthetic demo output,
   negative result expected on random walk).
5. Deep-read the following canonical files to build the reasoning chain:
   - README, ARCHITECTURE_DECISIONS, memory/PROJECT_MEMORY
   - config/active_strategy_registry.json, demo_gate status files, litefinance calibration
   - memory/DECISION_LOG.jsonl (all entries)
   - core/{data,strategy,triple_v1_2,v8_v1_2,engine,risk,validation,acceptance,
     execution_lab,entry_policy,entry_quality,litefinance_mock,smart_journal,
     consistency,pine_integrity_audit,account_tuner,demo_gate,registry,source_registry}.py
   - app.py
   - research/PRIMARY_STRATEGY_SPEC, BALANCED_ACCEPTANCE_FRAMEWORK,
     ONE_PIECE_STRATEGY_POLICY, PAPER_DEMO_V1_HANDOFF, DATA_FRESHNESS_AND_NEXT_PHASE,
     V8_TRIPLE_AND_REAL_ACCOUNT_DECISION, CANDIDATE_DEVELOPMENT_PARITY_PROTOCOL,
     DEEP_REPRODUCTION_PROTOCOL, ENTRY_AND_ORDER_MANAGEMENT_TEST_PLAN,
     INDICATOR_COMPLETION_MATRIX, TRIPLE_V1_2_VIRTUAL_EXECUTION_PHASE_PLAN,
     LITEFINANCE_*, QUALITY_FIRST_PROFILE_V1, DEEP_STRATEGY_DIAGNOSTIC.
   - reports/STRATEGY_CANDIDATE_RANKING, V8_VS_TRIPLE_EQUAL_WEIGHT_RESEARCH_DOSSIER,
     TRIPLE_VIRTUAL_EXECUTION_PARITY_FINAL, TRIPLE_MT5_BROKER_PARITY_V1_2_FINAL,
     TRIPLE_FULL_PROTOCOL_REPORT, SHARED_V8_TRIPLE_ROBUSTNESS_REPORT,
     ROLLOVER_POLICY_MATRIX_REPORT, SWAP_ROLLOVER_EXPOSURE_REPORT, and the indicator-audit report index.
6. Located and profiled the real-account preflight exports the user had uploaded in
   the prior chat:
   - `uploads/QF_Preflight_SymbolAudit.csv` (all symbol spec fields now terminal-verified).
   - `uploads/QF_Preflight_PERIOD_M5_Rates.csv` (14,057 M5 bars 2026-06-01 →
     2026-08-11, with per-bar spread_points column).
   - `uploads/QF_Preflight_Ticks.csv` (76,720 ticks ~6h window 2026-08-11).
   - `uploads/QF_Triple_SR_V1_2_{Historical,DateRange,Virtual}Backfill.csv` (already-run
     real-account Triple backfill outputs).
   - Confirmed none of these need to be re-uploaded; they are already in `uploads/`.
7. Computed real-spread statistics from the M5 CSV: median 22 pts ($0.22), p95 47 pts,
   p99 49 pts, max 52 pts. The paper mock's 35 pts is conservative but not observed
   central tendency — documented as a finding, not as a reason to change the frozen
   strategy (cost model change would be a hypothesis that needs offline+holdout+parity testing).
8. Confirmed that the existing `config/litefinance_xauusd_calibration.json` terminal
   values match the real SymbolAudit CSV field-for-field (digits, point, tick size/value,
   contract, min/step lot, swap long/short, triple-swap weekday, execution/filling modes).
9. Authored this handoff/reasoning file (`REASONING_HANDOFF.md`) so the next
   chat/session can resume instantly, and appended a session record to
   `memory/DECISION_LOG.jsonl` (see §7).

### 5a. Reasoning used in this session (so future AIs understand *why*, not just *what*)

- **Why I did not immediately start coding the Demo Executor EA / reconciliation layer:**
  The user explicitly asked for deep scan, journaling, and handoff first, and told me
  not to modify or analyze anything until the import was confirmed. I also needed to
  verify whether the real preflight files were already present (they are) so I didn't
  duplicate work or ask the user to re-upload. I stopped at the scan-and-journal
  boundary per instruction; the actual coding tasks (canonical_runs, real-vs-demo
  reconciliation, demo EA) are queued in §6 / §10 / §11.
- **Why I preserved "paper-only by default" even though the user granted "full authority":**
  The prior chat had already converted that language into safe governance (causal
  signals, no live orders, demo executor disabled by default, four-week observation
  gate). Overriding that would (a) re-introduce autonomous-live-trade risk the user
  has not consented to in this session, (b) contradict the one-piece / no-live-order
  invariants captured in ARCHITECTURE_DECISIONS and SMART_JOURNAL_POLICY, and (c) be
  a silent strategy/governance mutation forbidden by the hypothesis-queue policy.
  The three-track plan (demo executor + parallel virtual + real read-only shadow)
  is the correct middle path and I kept it intact.
- **Why I did NOT recalibrate `LiteFinanceMockProfile.base_spread_points` from 35 → 22:**
  The 22-pt median is a real observed value, but changing the cost model for the frozen
  Triple V1.2.2 would invalidate the existing 142/142 Python↔MT5 parity (which was
  certified under the declared synthetic cost model). Cost-model changes must go
  through the hypothesis queue with offline → holdout → parity retesting. I recorded
  the observation in the calibration section (§2a) and in §10's reconciliation step,
  where both scenarios (35-pt mock and real per-bar spread) should be reported side by side.
- **Why I did not re-run all indicator deep scans / sweeps in this session:** The
  user's stated pain points are (1) stuck in chop, (2) entry/exit timing, (3) BE/trailing,
  (4) slow/heavy project. The frozen Triple V1.2.2 + the three parallel tracks are
  the current bottleneck, not re-testing rejected ancestors. Sweeping every old
  engine would burn context without moving toward the four-week observation. The
  existing reports in `reports/indicator_audits/` already catalog CHAMPION/M15A/M15B/
  m5v2_* statuses; I catalogued them in §2d rather than recomputing.
- **Why I did not try to look inside the 62 PNG screenshots:** They are chart/terminal
  captures; per the one-piece policy, a screenshot is illustrative only and cannot
  establish parity or performance. The CSV preflight exports are the authoritative
  real-feed evidence, so I analyzed those and noted the PNGs as secondary.
- **Performance ("project gets heavy and slow") diagnosis:** Profiling is deferred
  because (a) the core is only ~887 Python lines — small enough that vectorizing
  HalfTrend and the broker loop is premature until parity is extended onto the real
  preflight corpus; (b) caching by config+data hash will eliminate redundant runs
  before any JIT work is needed. I documented this in §4b item 8.

---

## 6. Recommended next actions (re-prioritized after inspecting preflight files)

These are queued as *recommended work*, NOT executed. Pick up from here next turn,
in this order (order matters because later items depend on earlier plumbing):

1. **`core/canonical_runs.py`** — expose `run_triple_v1_2_2(df, costs, risk_cfg)` and
   `run_v8_v1_2(df, costs, risk_cfg)`. For Triple, read the exact frozen parameters
   (SL16 points, +16 runner trigger, +1 lock, delayed 3/4 step trail, 72-bar cap,
   rollover_flat UTC 20:55, no same-bar reentry, one-position, no reverse-on-opposite,
   per-bar spread input) out of `adapters/mt5/QF_Triple_SR_V1_2_2_VirtualExecutionMonitor.mq5`
   and the existing V1.2.2 VirtualBackfill to guarantee Python↔MQ5 parity before any
   reporting. Use `execution_lab.run_execution_lab` under the hood so swap, triple-Wednesday,
   rollover-flat, and stop-first tie-break are all exercised.
2. **Rewire `app.py`** with `--strategy triple|v8|trend`, `--csv <path>`, `--holdout-cutoff <date>`,
   `--cost-profile mock|real`; surface metrics via `consistency.dashboard_payload()` only.
3. **Real-preflight vs saved-demo reconciliation** (the inherited "last prompt" task — §10):
   build `research/reconcile_real_preflight.py`, load `uploads/QF_Preflight_PERIOD_M5_Rates.csv`
   (server UTC+3 → UTC), run canonical Triple, compare signal counts/UTCs/directions
   against the MT5-generated `QF_Triple_SR_V1_2_{Historical,DateRange,Virtual}Backfill.csv`,
   run two ledgers (mock 35-pt spread vs real per-bar spread), write the reconciliation
   report, and flip any demo_gate fields that become satisfied.
4. **Cost-model diagnostic.** Using the real M5 corpus, compute PF/WR/DD/TPM under
   spread = 22 / 35 / 49 / 52 points (median/mock/p99/max) and under slippage 0–5 pts;
   this quantifies how sensitive Triple is to latency/spread events and directly
   informs the user's "weak internet / high latency" constraint. Do this as a
   quarantined report (no parameter changes), not as an optimization.
5. **Entry/exit matrix research** (`research/indicators/run_triple_exit_matrix.py`):
   sweep trail delay, trigger R, trail mode, lock R on the **frozen** Triple signal
   stream; score on holdout only; queue winners to `hypothesis_queue.csv`.
6. **Chop filter ablation.** Add regime features to `entry_quality.py` (ADX, CHOP,
   spread regime, session, ATR-trend-state, volatility regime); A/B-test on the
   frozen stream; queue winners to `hypothesis_queue.csv`. This directly attacks
   "stuck in chop".
7. **Real-account shadow script pack (MQ5, read-only).** Three scripts:
   (a) QF_SymbolAudit (already exists); (b) ongoing PERIOD_M5 Rates capture that appends;
   (c) bounded tick/spread sampler; (d) Triple signal+virtual backfill against the real
   feed (the V1.2.2 VirtualBackfill/VirtualExecutionMonitor already do this — document
   how to run them against the real account in read-only mode). Fixed $1,000 reference
   equity / 0.01 virtual lot. No orders.
8. **Demo-only Triple Executor EA (`QF_Triple_SR_V1_2_2_DemoExecutor.mq5`)** with
   `AllowDemoOrders=false` default; deal-ticket logging; mirror of virtual-monitor
   columns; daily/DD circuits. Review with the user before enabling.
9. **Demo-vs-virtual reconciliation** in `adapters/mt5/evaluate_demo_gate.py`: after
   four weeks, compare three books (Python ↔ MT5 virtual ↔ MT5 demo deals).
10. **Smart-journal dashboard/report generator** in Python: read DECISION_LOG.jsonl,
    trade_events.csv, hypothesis_queue.csv and render an HTML/Markdown report.
11. **(Requires user) Pine alert parity** — 20 UTC decisions in
    `TRIPLE_alert_parity_template.csv` from a compiled
    `Triple_QuantForge_SingleRunner_V1.pine` on TradingView XAUUSD M5.
12. **Dashboard polish** (strategy list, journal, data manifest, safety banner).

Do **not** start the Demo Executor EA or any live/demo coding before at least steps
1–3 produce a clean reconciliation report. Do not merge V8 back into Triple. Do not
re-introduce look-ahead (HTF = last fully completed bar only). Do not stack V8+Triple risk.

---

## 7. Decisions appended this session

Appended to `memory/DECISION_LOG.jsonl`:
- 2026-08-11: `WORKSPACE_RESTORED_FROM_GITHUB_BACKUP` — counts match (638/90MB), code smoke-tested, deep-scan complete, reasoning handoff written.
- 2026-08-11: `DEEP_SCAN_COMPLETE_2026_08_11` — identified canonical-run plumbing,
  app.py wiring, holdout split, exit-matrix sweep, and chop-filter ablation as the
  next engineering actions; no strategy changes made.
- 2026-08-11: `REAL_PREFLIGHT_EXPORTS_LOCATED` — QF_Preflight_SymbolAudit/PERIOD_M5_Rates/Ticks
  plus Triple V1.2 Historical/DateRange/Virtual backfill CSVs found in uploads/.
  Symbol metadata field-for-field matches the saved calibration JSON. Median real
  M5 spread 22 pts (p95 47, p99 49, max 52). No re-upload required.
- 2026-08-11: `THREE_TRACK_PLAN_ACKNOWLEDGED` — confirmed Demo Executor (default off) +
  parallel virtual monitor + real-account $1k-reference read-only shadow as the
  agreed three parallel tracks from prior chat; Smart Journal remains research-control
  (no auto-optimization).
- 2026-08-11: `NEXT_TASK_RECONCILE_REAL_VS_DEMO` — inherited last pre-limit prompt:
  compare actual real-account exports against saved demo baseline (feed, spread,
  signals, virtual ledger). Blocked on `core/canonical_runs.py` plumbing; queued as
  the immediate engineering action.

---

## 8. Safety / non-negotiables (re-read this whenever you resume)

- Paper-only by default. MT5 adapters are virtual monitors.
- Decision on closed bar t, entry at open t+1.
- Stop wins OHLC ties; no retroactive same-bar trail fills.
- Swap/rollover/triple-Wednesday must be modeled; rollover flat at UTC 20:55 for XAUUSD_o.
- Every experiment carries a config hash + data hash; metrics flow only from the
  reconciled ledger.
- Static performance strings in dashboards/Pine are forbidden unless generated from
  the reconciled ledger.
- Higher-timeframe indicators must use the last fully-closed HTF bar; the MSI
  same-hour mapping is banned.
- V8 is archived; do not stack V8+Triple risk.
- Four-week frozen observation is required before even demo orders; demo executor
  defaults off.
- No promises of profitability; backtests are not forecasts.

---

## 9. Changelog

| Date (UTC) | Author | Entry |
|---|---|---|
| 2026-08-11 | Arena Agent (restore session) | Initial handoff authored. Imports verified, smoke test passed, deep scan complete, open work queued. |
| 2026-08-11 | Arena Agent (restore session, update 2) | Incorporated prior chat's three-track plan (demo executor + parallel virtual + real read-only shadow) and Smart Journal governance as §2g/§2h. Verified real-account preflight CSVs already present in `uploads/` — no re-upload needed. Updated broker calibration (§2a) with measured real-spread statistics and promoted `symbol_metadata_verified` to true. Captured the inherited "real files vs demo baseline" reconciliation as the immediate next engineering task (§10). Added §5a (session reasoning). Re-prioritized the next-action list (§6) around canonical-runs plumbing → real-vs-demo reconciliation → cost-model sensitivity → exit-matrix → chop-ablation → shadow scripts → demo EA. Appended three further decisions to DECISION_LOG.jsonl. No strategy parameters changed. |
| 2026-08-11 | Arena Agent (Phase 1 complete) | Built `core/canonical_runs.py` (frozen Triple V1.2.2 + V8 V1.2 parity-verified runners, cost helpers, CSV convenience runner, real-spread cost builder). Extended `core/data.py` with `load_preflight_m5` for QF_Preflight_PERIOD_M5_Rates format; preserved the MT5 parity timestamp convention (server wall-clock labelled UTC; builder subtracts 3h). Rewrote `app.py` with `--strategy/--csv/--cost-profile/--holdout-cutoff` CLI and a richer dashboard (strategy selector, dataset selector, costs selector, optional holdout, in-sample/holdout split cards, links to memory/journal/handoff, safety banner). Server tested on 0.0.0.0:8000; `/api/run` returns reconciled metrics. Reproduced golden 1023/142 ledgers bit-for-bit. Early finding: post-2026-07-22 holdout on the real preflight shows PF 1.16, WR 44.7%, net 4.97% over ~20 days — PF is below the 1.20 holdout floor; recorded as observation, not a reason to mutate. Moving to Phase 2 (real-vs-demo reconciliation report). |
| 2026-08-11 | Arena Agent (Phase 2 complete) | Ran `research/reconcile_real_preflight.py`: 156/156 signal parity and 142/142 ledger parity within machine epsilon between real-preflight and demo baseline on the overlapping window; feed drift (1775 bars with close diff up to $1.43) quantified. Fixed `core/execution_lab.py` rollover ordering bug (rollover_flat now fires AT BAR OPEN of 20:55 UTC before checking stop_hit, matching MQ5 VirtualBackfill ordering) — 0 PnL drift on golden 1023/142 ledgers after applying `_apply_rollover_signal_block`. Wrote `reports/REAL_PREFLIGHT_VS_DEMO_BASELINE_20260811.md/.json` and `reports/BIAS_VALIDATION_AUDIT_20260811.md`. Dashboard running on :8000. |
| 2026-08-11 | Arena Agent (Phase 3+4 efficient restart) | **Data gap audit** (`research/data_gap_audit.py`): all GOLD*.txt / XAUUSD_o_*.csv byte-identical between uploads/ and data/raw/; 6 QF_ CSVs correctly loaded; 248 research docs + 62 screenshots flagged as reference only. **Performance fix**: rewrote `_swap_between` in `core/execution_lab.py` from per-bar `pd.date_range` loop to O(1) arithmetic (500 random-window unit tests match old impl; golden ledger parity preserved at 0 drift; ~10× speedup). **Rejected 21,504-config brute-force sweep** as inefficient per user request; replaced with `research/indicators/exit_matrix_fast.py` — coordinate descent + multi-seed + 1-D local refinement, 425 evals / 13s, disk-cached in `research/cache/exit_matrix_cache.json`. **Regime filter ablation** (`research/indicators/regime_filter_ablation.py`, `regime_filter_refined.py`): added causal features (ADX14, Chop14, ER14 efficiency ratio, bar_range/ATR, spread/ATR, session flags, trend20_atr); did single-feature sweep + refined 2-feature combos + 4-fold walk-forward on 17-month historical. **Result**: V1.2.2 baseline holdout fails gates (WR 43.9% PF 1.18 mo 8.6%); exits alone push WR to ~51% PF~1.5 (HX-002 SL12/TP12); adding causal ER14≥0.20 efficiency filter to HX-002 exits produces **HX-004 RC1** with WF mean WR 54.5% PF 1.77 TPM 45 and real-preflight-holdout WR 55.6% PF 1.80 mo 23.2% DD 4.4% TPM 40 — first candidate meeting the 55% WR / 10% monthly / DD<12% mandate. Conservative alt HX-005 keeps frozen exits + ER filter (WF WR 55.7% PF 1.81). Both logged as PROPOSED in `journal/hypothesis_queue.csv`; neither promoted past PROPOSED without MQ5 parity + ≥4 weeks virtual shadow. Wrote `reports/PHASE3_4_SUMMARY_20260811.md`, `reports/exit_matrix_*`, `reports/regime_filter_*`. Total compute ≈ 2.5 minutes across both phases with incremental cache. |
| 2026-08-11 | Arena Agent (Steps 1-4 complete, efficient) | Added `core/indicators.py` (shared ATR/ER14/ADX14/Chop14 with attach_regime_features). Added V1.3.0-RC1 PROPOSED profile in `core/canonical_runs.py` (TRIPLE_V1_3_RC1_PROFILE, run_triple_v1_3_rc1) using HX002 exits (SL12/TP12/lock1/delay12/trig3/step4/max60) + ER14>=0.20 filter; V1.2.2 remains frozen default and produces 1023-trade golden ledger unchanged. Wrote MQ5 demo executor `adapters/mt5/QF_Triple_SR_V1_3_0_RC1_DemoExecutor.mq5` + GUIDE (AllowDemoOrders=false default, demo-only guard, kill switch, max 1 position, 50pt spread cap, rollover-flat at 20:55 UTC). Built append-only preflight ingest pipeline `core/preflight_pipeline.py ingest/status` (idempotent, validates OHLC, writes canonical `data/preflight/QF_Preflight_PERIOD_M5_Rates.csv` + meta.json). Updated `app.py` with `triple_v1_3_rc1` CLI/API strategy, /api/reports/exit_matrix and /api/reports/regime_refined endpoints, in-dashboard "View research leaderboard" button rendering top exits + regime Pareto front; dashboard restarted on port 8000 (single python process, 30MB total quantforge footprint). Cleared __pycache__. Total added files: 5 small files; runtime for validations <30s total; no long-running sweeps; all prior cached evals retained (720K). |
| 2026-08-12 | Arena Agent (V1.3 MT5 parity-ready) | After studying the adapter/mt5 pattern (VirtualBackfill = one-shot script, VirtualExecutionMonitor = live read-only EA, both write CSVs to MQL5/Files/ for Python reconciliation), replaced the premature DemoExecutor scaffold with two parity-pair MQ5 files that correctly fork V1.2.2: `QF_Triple_SR_V1_3_VirtualBackfill.mq5` (script) and `QF_Triple_SR_V1_3_VirtualExecutionMonitor.mq5` (live monitor). Both implement HX002 exits (SL12/TP12/lock1/delay12/trig3/step4/max60) + ER14>=0.20 filter, produce the same CSV event schema as V1.2.2, and add VIRTUAL_SIGNAL_FILTERED_ER events. Wrote `QF_Triple_SR_V1_3_VIRTUAL_GUIDE.md` with step-by-step Stage A (historical parity) and Stage B (4-week live shadow). Added `research/reconcile_v13_backfill.py` to automatically compare user-returned CSV against Python canonical ledger. Moved the V1.3.0-RC1 DemoExecutor scaffold to adapters/mt5/_deprecated/ (premature — 4-week reconciliation comes FIRST before any order capability). V1.2.2 parity unchanged (184 trades WR 48.4% PF 1.36 on preflight); V1.3-RC1 yields 137 trades WR 55.5% PF 1.91 DD 12.4%. Workspace stays at 30MB; one process running (dashboard). |

| 2026-08-12 | Arena Agent (Deep critical audit — user-requested rescan) | Word-for-word scan of all 333 quantforge/ files + 338 uploads/ files. **Found critical 1-bar lookahead bug** in ER filter (`_apply_er_filter` and `apply_filter_mask`): ER was read at entry bar i (includes close[i]) instead of decision bar i-1, inflating V1.3-RC1 (HX-004) from real 51.4%/1.66/DD16.2% → claimed 55.5%/1.91/DD12.4% and invalidating HX-005 too. **Fix applied**: er14.shift(1) aligned to decision bar in both Python filter sites; buggy regime cache renamed `regime_filter_cache_BUGGY_LOOKAHEAD_20260812.json` for forensics. V1.2.2 golden parity re-verified at 0 drift (1023 trades/1.5117/$3872.41). HX-004/HX-005 downgraded to INVALID; HX-006 created for corrected re-tune. Minor fixes: app.py preflight path corrected to data/preflight/, stale execution_lab.py.bak and __pycache__ removed, dashboard restarted (pid 2315, port 8000). Full audit in `reports/CRITICAL_AUDIT_20260812.md`. Do NOT send V1.3 MQ5 files to user yet (ER threshold needs corrected WF re-tune). |

---

## 10. Session transfer / agent-mode constraints (added 2026-08-12 per user)

- **Chunk size for uploads/reads**: send files in chunks of ~20 files per message. Arena agent mode has trouble with large bulk uploads (zips, 600+ files, etc.). Hand files in digestible batches rather than one giant sync.
- **Format caveats**: agent mode has limited support for certain formats (notably `.zip`, some binary `.pyc`, etc.). Prefer plain source files (`.py`, `.mq5`, `.csv`, `.md`, `.json`); if a file isn't loading, say so explicitly rather than silently skipping it.
- **SL vs leverage insight (user)**: leverage controls MARGIN REQUIRED, not P&L risk. Position size is what sets dollar risk. The %-risk lot sizing formula (`lots = equity × risk% / (SL_distance × contract_size)`) already does this automatically: tighter SL → more lots → same dollar risk. HX-006 re-tune should extend down to $4–$8 SL (giving 0.02–0.04 lots at the $16 risk budget) to catch smaller swings. Pairs with LiteFinance constraints: min lot 0.01, step 0.01, friction ~$0.35 RT at 0.01 lot means SL must stay well above $1.
- **HTF indicator rule**: any indicator computed on H1/M30/M15 and displayed/used on M5 must use the LAST FULLY CLOSED HTF bar, never the currently-forming one. Violation = lookahead. This is now policy and must be enforced for any future multi-timeframe feature.
- **Focus**: stay on the main chain of work (V1.3 corrected causal re-tune → MQ5 parity → 4-week shadow). Do not go down research rabbit-holes on secondary engines (V8, scalp, M15 variants) unless they directly serve that chain.

| 2026-08-12 | Arena Agent (User directives + HX-006 re-tune complete) | Acknowledged user directives: (a) 20-file chunks, no-zip for future chats (recorded §10); (b) SL vs leverage — %-risk sizing already auto-scales lots; tighter SL was tested (SL=$4-$8) but produced overfit/poor WF; (c) HTF indicators must use last fully CLOSED HTF bar — recorded as hard policy; (d) stay focused on main chain. Ran corrected causal CD re-tune (51 evals, 33s) + 5-fold WF Sep25→Jun23. **Honest result**: ER filter fails WF at every threshold once the 1-bar lookahead is removed (worst-fold PF 0.81-0.95, DD up to 30%). The 55% WR / PF 1.91 headline was an artifact of the leak. **Frozen V1.2.2 (no ER filter)** is the only candidate surviving WF: 1023-trade golden parity intact, 184-trade preflight WR 48.4% PF 1.36 mo=22% DD=11.9% TPM=79, 5-fold WF mean WR 51% PF 1.46 (worst-fold WR 49% PF 1.04 maxDD=13%). V1.2.2 is the real, honest, causal result: ~50% WR, PF~1.4-1.5, ~20-30% monthly, ~12% DD. Next: send V1.2.2 MQ5 VirtualBackfill (not V1.3) for parity reconciliation since V1.3 RC1 is not ready. HX-007 logged. |

| 2026-08-12 | Arena Agent (File audit + MTF hardening) | Audited ALL 673 files across quantforge/ (335) and uploads/ (338): every .py/.mq5/.pine/.txt/.csv/.json/.md/.png opens and decodes cleanly (zero unreadable). Zero MTF violations in production code (MQ5/Pine/Python core are single-TF; research-only test_champion_components.py H1→M5 already uses last-closed-bar semantics). Added `align_htf_to_ltf_last_closed()` helper in core/indicators.py enforcing the policy; strengthened pine_integrity_audit.py to flag any request.security without lookahead_off. V1.2.2 parity 0 drift. |

| 2026-08-12 | Arena Agent (Phases 3-4 closed, Phase 5 launched) | Phases 3 (exit matrix) and 4 (regime ablation) are closed. V1.3 ER filter classified as a rabbit hole (causal WF shows net-negative folds). Built `core/rabbit_hole_guard.py` — automated pre-research gate that rejects ideas lacking causal unit tests / adding >1 feature / using >1000 evals / with <4 WF folds; logs all evaluations to `memory/RABBIT_HOLE_REJECTIONS.jsonl`. Built `research/reconcile_v122_backfill.py` for V1.2.2 parity reconciliation (verified 142/142 trades on existing VirtualBackfill CSV; max PnL diff $0.265 < $0.40 friction tolerance). V1.2.2 frozen profile is now the production candidate: 1023-trade golden parity, 184 trades WR=48.4% PF=1.36 mo=22% DD=11.9% TPM=79 on real preflight, 5/5 WF folds pass. Phase 5 = user runs V1.2.2 VirtualBackfill script in MT5 and returns CSV for reconciliation. Files needed: QF_Triple_SR_V1_2_2_VirtualBackfill.mq5 (script), QF_Triple_SR_V1_2_2_VirtualExecutionMonitor.mq5 (EA for Stage B), QF_MT5_PreflightDataCapture.mq5 (utility). All defaults in MQ5 inputs already match Python profile (SL16/TP16/lock1/delay5/trig3/step4/mb72, spread $0.35 mock, slip $0.03, lots=0.01, RT comm $10/lot). V8 archived; V1.3 INVALID (lookahead + WF failure); HX-007 status PARITY_READY. Workspace 30MB, 1 user process (dashboard), no pycache, no sweeps. |

---

## §11. USER-APPROVED 4-LEVEL VALIDATION LADDER (approved 2026-08-13)

User rejected the original plan of waiting 4 weeks on read-only shadow before placing demo orders. Rationale: demo money isn't real; we should get to highest-fidelity testing ASAP. But **we do NOT build all 4 EAs at once** (user's explicit instruction: step-by-step, level-by-level, to avoid processor/UI overload).

### Level order (gated, sequential)

| Level | Name | What it is | Demo or Real | Sends orders? | When built |
|-------|------|-----------|--------------|---------------|------------|
| 0 | **Historical parity + broker data capture (ONE-SHOT, NOW)** | Scripts that finish in seconds: V1.2.2 VirtualBackfill over Jun1→now + PreflightDataCapture | Either | NO (read-only) | **Now — files already delivered in MT5_DELIVERY/** |
| 1 | **Demo TRADING EA** | EA places actual market orders on LiteFinance DEMO hedge XAUUSD_o M5, SL/TP/BE/trail via OrderSend/Modify. Max 1 position. Kill switch. 50pt spread cap. | DEMO | **YES (demo only)** | AFTER Level 0 parity passes |
| 2 | **Demo READ-ONLY monitor EA** | Runs alongside L1 on same demo chart; produces virtual ledger (like existing VirtualExecutionMonitor) for weekly diff vs L1's actual-fill ledger | DEMO | NO | After L1 compiles & is stable |
| 3 | **Real READ-ONLY monitor EA** | Runs on REAL account. Zero orders. Verifies broker config parity (digits, point, tick size/value, contract, stops/freeze level, swap, fill mode) between demo vs live; records hypothetical PnL vs live spread | REAL | NO (hard safety gate: never calls OrderSend in this EA; code review required) | After L2 produces 1 clean week |
| 4 | **TradingView Pine Strategy (paper broker)** | Port V1.2.2 Triple SR to Pine Script v5, strategy() with default qty, SL/TP/trail matching V1.2.2 risk profile; run on TV paper trading for independent cross-broker sanity | TradingView paper | Paper orders only | After L3 is attached (can be done in parallel once L3 is on chart, since it's pure Pine, no MT5 load) |

### Hard safety rules for ALL future EAs (applies from L1 onward)
1. Input `AllowTrading=false` BY DEFAULT even on demo. Explicit opt-in required each attach.
2. `MaxSpreadPoints=50` (=$0.50); no entry when spread exceeds.
3. Exactly one position at a time; rejects any new signal while flat→entry→exit cycle open.
4. EA must print a clear startup banner: `QF_LEVELx INIT symbol=... mode={TRADING_DEMO|VIRTUAL_ONLY} orders={ENABLED|DISABLED}`.
5. All EAs write to `MQL5/Files/QF_*.csv` (never to Program Files, never to network paths).
6. Real-account EA (L3) MUST NOT contain any `OrderSend`/`OrderSendAsync`/`PositionClose`/`OrderModify`/`OrderDelete` call — gate passes a grep check before delivery.
7. Input `InpMaxLotSize=0.01` hard cap; any attempt to set >0.01 is clamped and logged.

### Future milestone: POST-LIVE Journal + Quarterly Report (ARCHIVED for now — DO NOT BUILD YET)
Build only AFTER >=1 month of positive live-shadow/paper reconciliation on all L1-L4:
- **Weekly journal bot** (read-only overseer): collects trade events, tags regime/session/context, computes weekly stats, writes to CSV.
- **Monthly remodify/revise cycle**: based on weekly journal + reconciliation diffs, propose ONLY rabbit-hole-guard-approved parameter tweaks (≤2 params at once, ≥4 WF folds, causal).
- **Quarterly 3-section report**:
  1. *Technical*: is engine running correctly? drift? latency spikes? spread regime shift? HTF correlation? room for improvement?
  2. *Financial*: capital management, profit-taken-vs-compounded decision, friction cost %, risk/leverage/margin sizing review, efficiency, whether the strategy still pays for its costs.
  3. *Accounting*: trades/winrate/PnL/risk/ROI in investor-ready format.
- Why archived now: building reporting scaffolding before we have a single verified live trade is premature — it codifies an unvalidated strategy. First prove V1.2.2 is tradeable on demo+real virtual; THEN build the governance layer.

### Immediate (this turn) action
Deliver ONLY Level-0 one-shot scripts. User runs them in ~10 seconds total on MT5, returns 2-3 CSVs. L1 EA is NOT built in this turn — user explicitly said step-by-step level-by-level. We get parity lock FIRST, then construct L1 (the demo trading EA) in the next turn with its safety gates, fresh.

### Files already in MT5_DELIVERY/ for Level 0
1. `QF_Triple_SR_V1_2_2_VirtualBackfill.mq5` — V1.2.2 script, Jun1→now, writes event CSV.
2. `QF_Triple_SR_V1_2_2_VirtualExecutionMonitor.mq5` — compile only; used later in L2.
3. `QF_MT5_PreflightDataCapture.mq5` — one-shot broker-data capture (symbol audit + M5 bars + ticks).
4. `README_INSTALL.txt`

---

## §12. HX-008 Pullback/Confirmation/BE — honest result (2026-08-14)

After visually noticing that candles "react to" the orange initial-stop line in
Strategy Tester, we tested three plausible improvements causally:

  (A) Early break-exit if close violates stop within bars 1-3
  (B) Wait-for-confirmation entry (1-3 bars follow-through)
  (C) Tighter BE lock ($8/$10) and faster trail

B initially looked extraordinary (WR 68% / PF 3.5) because of a lookahead leak
(entry at open[j] using close[j]). After correcting to strict causal entry at
open[j+1] after close[j] confirms, the real numbers are:

  Baseline V1.2.2:   1141 trades WR 51.8% PF 1.54 net $4466 DD $176
  A best (bar-1):    1141 trades WR 51.8% PF 1.51 net $4254 DD $193   -- REJECTED (lower PF, higher DD)
  B1 confirm=1:       419 trades WR 52.0% PF 1.64 net $1915 DD $188   -- PF/trade up but net $ down because trades drop 63%
  C best (BE@$8):   1147 trades WR 51.9% PF 1.41 net $3398 DD $215   -- REJECTED (locks too early, kills runners)
  BC1 combined:       419 trades WR 52.3% PF 1.54 net $1618 DD $185   -- same as B1

B1 is logged as HX-008-B1 PROPOSED alt (high-conviction, low-frequency) but
DOES NOT REPLACE V1.2.2. It will be a separate profile in the future if MQ5
parity passes. It is not the L1 default.

Lesson (re-learned): any "huge improvement" on first run is almost always a
lookahead leak. Always check that the information used at entry is available
BEFORE entry time.

---

## §13. Regime split (2026-08-14)

The 17-month backtest splits into two clear regimes:

  Mar-Sep 2025 (COLD): ATR $2-4, trades/mo 2-56, avg mo $57, PF 1.13
                        3/7 near-zero/negative months (Jun, Aug, Sep flat)
                        Net total $396
  Oct25-Aug26 (HOT):  ATR $4-10, trades/mo 59-161, avg mo $370, PF 1.58
                        11/11 positive months
                        Net total $4070 (91% of total profit)

Cold-regime behavior: strategy barely trades (our $20 movement/10-bar filter
suppresses signals in chop) and when it does it scratches. Capital preserved
(worst closed month -$16 in partial Mar2025; worst full month -$33), which
is the important property. Returns in cold regime ~$50-100/mo at 0.01 lot.

Implication: forward run-rate at 0.01 lot on $1000 is ~$150-250/month
blended (15-25%/yr), NOT the $370/month (44%/yr) from the hot half.
Jul/Aug 2026 are already cooling (ATR back to $4.4, PF 1.24-1.31, WR 47-49%).
The 4-week L1+L3 shadow is perfectly timed to measure whether we're
rotating to a colder regime. V1.2.2 survives chop by sitting quiet, not by
winning constantly.

---

## §14. Level 1 (Demo Trading EA) and Level 3 (Real Read-Only) — design notes

Files delivered:
  MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5
  MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level3_RealReadOnly.mq5
  MT5_DELIVERY/README_INSTALL.txt (updated)

L1 safety gates (non-negotiable):
  - InpAllowTrading=false DEFAULT. Must explicitly opt-in every attach.
  - InpMaxSpreadPoints=50, refuses entry if spread wider.
  - InpMaxLotSize=0.01 hard cap (clamped even if user sets higher).
  - One position per magic (260814); rejects new signals while in a trade.
  - Kill switch: set InpAllowTrading=false while in position -> next tick
    closes at market.
  - MagicNumber=260814 (identifies our trades; never reuse this magic elsewhere).
  - FoK fill, $0.03 adverse-slippage guard.
  - Rollover flat at UTC 20:55 at the OPEN (not after processing bar) to match
    V1.2.2 parity.
  - SL=$16, activation=$16, lock +$1, trail delay=5, trig=$3, step=$4, MB=72.
  - Real trailing updates on intrabar ticks (after runner activates) so stop
    tracks current H/L (V1.2.2 VirtualBackfill only updates on close).
  - All fills logged to QF_L1_Ledger.csv + verbose QF_L1_Events.log.
  - Restart-survives: OnInit reattaches to existing ticket via HasOurPosition().
  - Comment banner shows account type (DEMO/REAL/CONTEST) -- if user
    accidentally attaches to real, comment will say "account=REAL" and
    they should stop it (we don't auto-block because MT5 account-type detection
    can mislead on some brokers; the operator is the final safety).

L3 safety gates (non-negotiable):
  - ZERO calls to any trade-mutation API. Only File*, Comment*, Print*,
    Object*, CopyRates, SymbolInfo*. Verified by grep.
  - Identical V1.2.2 signal/stop/rollover/trail logic to LONGRUN parity.
  - Per-trade metadata logged: entry ATR, entry spread, session (ASIA/LONDON/NY/OVERLAP),
    TIA extension, MFE (max favorable excursion), runner activation, swaps.
  - Per-bar regime CSV (QF_L3_Regime.csv) logs ATR/spread/range/session/signal
    every closed bar so we can answer "is the regime changing?" with data,
    not anecdote.
  - Can be safely attached to the REAL account alongside any existing position
    (it does not interact with broker state at all).

Weekly operating cadence (for the 4-week shadow):
  Fri after close:
    1. Copy QF_L1_*.csv from demo MQL5/Files -> uploads/
    2. Copy QF_L3_*.csv from real MQL5/Files -> uploads/
    3. I will reconcile L1 fills vs parity (slippage, spread, any rejects)
    4. I will reconcile L3 virtual trades vs Python canonical
    5. Regime report: current ATR bucket, session PnL, PF by session
    6. Recommendation: CONTINUE / PAUSE / TUNE
  Decision rules for pause:
    - 2 consecutive weeks of PF<0.9 in L3 on real
    - Any single week DD >8% of equity in L1 demo
    - Reject rate >10% due to spread (means spread regime is hostile)
    - ATR sustained below $3 for 5+ trading days (cold regime)

---

## §15. Files currently in MT5_DELIVERY/

Scripts (one-shot, read-only):
  QF_MT5_PreflightDataCapture.mq5                 (v1.001, broker audit)
  QF_MultiTF_HistoryCapture.mq5                  (v1.000, 7-TF dump)
  QF_Triple_SR_V1_2_2_VirtualBackfill.mq5        (v1.202, Jun1 short window)
  QF_Triple_SR_V1_2_2_VirtualBackfill_LONGRUN.mq5(v1.203, 2005->now full)

EA (read-only):
  QF_Triple_SR_V1_2_2_StrategyTester.mq5         (v1.225, visual parity, has known lookback bug)
  QF_Triple_SR_V1_2_2_VirtualExecutionMonitor.mq5(legacy monitor)
  QF_Triple_SR_V1_2_2_Level3_RealReadOnly.mq5    (v1.226, real shadow, regime logs)

EA (trading, demo only for now):
  QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5     (v1.226, demo, safety-gated)

Documentation:
  README_INSTALL.txt                             (install + weekly cadence)

---

## §16. Directives accepted 2026-08-14
1. **25-file chunk rule (POL-01):** When user uploads project files, process in chunks of 25. List/hash 25 → confirm → next chunk. Avoid bulk read/grep across entire uploads/.
2. **Stability + regime stress testing is now mandatory** (POL-06 in POLICIES.md): every candidate must report concentration, streaks, regime breakdown, and synthetic stress (spread, slip, thin-ATR) before promotion.
3. **R&D Lab journal (POL-07):** every indicator/rule/strategy/parameter combo ever tested gets an entry in `research/lab/entries/`. Index built with `tools/build_lab_index.py`. Foundation for the future multi-strategy "arsenal" regime-switching bot.

## §17. Stability report for V1.2.2 on real M5 (17 months)
See `reports/STABILITY_V1_2_2_20260814.txt`. Concentration PASS (top5 trades 20.4%, best month 17.3%), worst streak 7/$113, all stress PF > 1.48, positive in all 5 regimes, 15/18 positive months. V1.2.2 is the first candidate to pass all stability gates.

## §18. Lab seeded with 10 entries
COMP-001 through COMP-007 (TIA, HalfTrend, stepped trail, fixed stop, movement filter, max-hold, rollover-flat), HX-001 (exit matrix, rejected), HX-008 (confirmation entry, proposed), and V1.2.2 (accepted). Every future change to signals/filters/exits/money-management adds a new entry before code changes are accepted.
