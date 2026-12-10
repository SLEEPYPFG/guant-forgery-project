# CAPACITY PRESERVATION AUDIT — 2026-08-15
_Audit ID: AUD-004. Audit class: T7 FULL_SYSTEM capacity triage per user SAFE_CLEANUP prompt. Audit mode: READ-ONLY. OS-rev: 3. Context source: CURRENT_CONTEXT + PLATFORM_CONTINUATION_SUMMARY. Trigger: user workspace overload + SAFE_QUANTFORGE_WORKSPACE_CAPACITY_CLEANUP_PROMPT.md upload._

**NO FILES WERE DELETED, MOVED, RENAMED, ARCHIVED, COMPRESSED, OR MODIFIED DURING THIS AUDIT.** All measurements/hashes are read-only.

---

## 1. LIVE WORKSPACE MEASUREMENTS

| Metric | Value |
|---|---|
| Timestamp | 2026-08-15 10:58 UTC |
| `/home/user/quantforge/` | **44 MB**, 393 files |
| `/home/user/uploads/` | **106 MB**, 355 files |
| Other (`.wget-hsts`) | 4 KB |
| **Workspace total** | **149 MB**, 748 files |
| Arena displayed cap | 128 MB (per prior reading; over by ~21 MB) |
| 80% target (~102 MB) | requires ~47 MB recovery |
| Under-cap target (<128 MB) | requires ~21 MB recovery |
| Excluded by snapshot (`.arena`, `.cache`, `node_modules`, etc.) | not present / empty in this sandbox |

## 2. LARGEST CONTRIBUTORS (sorted)

| Rank | Path | Size | Note |
|---|---|---|---|
| 1 | `uploads/` sweep/engine pre-frozen `.txt` research (249 files) | **22.9 MB** | v72/eroe/lro/lrc/ht/lri/bias/order_mgmt/trail/sweep/engines |
| 2 | `uploads/QF_History_*_Rates.csv` (7 HTF+M* demo captures) | **38.0 MB** | unique long demo M1/M5/M15/M30/H1/H4/D1 — KEEP |
| 3 | `uploads/Screenshot *.png` (65 files) | **11.3 MB** | chat-pasted images |
| 4 | `uploads/GOLD m{1,5,15,30}.txt` + `GOLD h1.txt` (5 files) | **22.6 MB** | byte-identical to `quantforge/data/raw/GOLD *` |
| 5 | `quantforge/data/collected/*/QF_Preflight_Ticks.csv` (demo+real) | **11.1 MB** | 84K/77K tick rows; not loaded by any active code path |
| 6 | `uploads/QF_Preflight_*.csv` (Rates+Ticks+SymbolAudit) | **6.8 MB** | byte-duplicates of `data/collected/real_preflight_20260813/*` |
| 7 | `quantforge/research/cache/exit_matrix_cache.json` | 515 KB | reproducible cache; loaded by exit runners |
| 8 | `quantforge/research/cache/regime_filter_cache_BUGGY_LOOKAHEAD_*.json` | 203 KB | forensics-only; no active code loads it (G-106) |
| 9 | `quantforge/REASONING_HANDOFF.md` | 71 KB | narrative superseded by PROJECT_OS |

---

## 3. KNOWLEDGE / SOURCE-OF-TRUTH SUMMARY

Per live OS Charter (rev3), config registry, and canonical files:

- **Project purpose:** causal, parity-verified, paper-first trading research engine for XAUUSD M5 on LiteFinance MT5; frozen strategy Triple SR V1.2.2; four-week L1+L3 shadow next.
- **Project OS** governs continuity/evidence/handoff/approval at `/home/user/quantforge/PROJECT_OS/` (7 files, 196 KB).
- **Continuous Updater (Subsystem 3)** = T1–T7 triggers + rotating J-00..J-18 audit map integrated in OS §05_I / §02_J/K.
- **Frozen V1.2.2 canonical code** = `core/triple_v1_2.py`, `core/execution_lab.py`, `core/engine.py`, `core/data.py`, `core/indicators.py`, `core/stability.py`, `core/rabbit_hole_guard.py`, `core/canonical_runs.py`, `core/litefinance_mock.py`; MQ5 side = `MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5`, `…_Level3_RealReadOnly.mq5`, `…_VirtualBackfill_LONGRUN.mq5`, `README_INSTALL.txt`.
- **V8 = ARCHIVED** (fails balanced DD/PF/TPM). Source `core/v8_v1_2.py` and all V8 adapters/reports/audits are historical evidence; nothing depends on them for reproduction of V1.2.2.
- **Versions V1.0/V1.1/V1.2(not-1.2.2)/V1.3/V1.3RC1 = SUPERSEDED** by frozen V1.2.2 + LONGRUN parity.
- **m5v2 A/B/C, CHAMPION, M15A, M15B** = REJECTED/ARCHIVED candidates per `research/INDICATOR_COMPLETION_MATRIX.md`.
- **Data lineage:**
  - Golden parity OHLC sets = `data/raw/GOLD m5.txt` (100,022 bars Jan22'25–Jun23'26) — THE canonical set for 1023-trade historical run. Other GOLD timeframes (`m1/m15/m30/h1.txt`) only used for HTF indicator validation and data-validation manifests.
  - LONGRUN parity canonical = `data/collected/longrun_20260814/QF_Triple_SR_V1_2_VirtualBackfill_{REAL,DEMO}_LONGRUN.csv` (1143 trades, triple-parity lock).
  - Demo/Real preflight M5 Rates in `data/collected/{demo,real}_preflight_20260813/QF_Preflight_PERIOD_M5_Rates.csv` = distinct rates feeds (demo vs real diverge 16.2%). `data/preflight/QF_Preflight_PERIOD_M5_Rates.csv` is an older ingestion artifact (Jun1–Aug11) with ISO timestamps; code paths in `core/preflight_pipeline.py` and `app.py` still default to it but it stops at Aug11 while real/demo cover to Aug13.
  - Preflight Ticks CSVs = raw tick captures used once for the `reconcile_real_preflight.py` tick-sample audit (output written to reports/REAL_PREFLIGHT_VS_DEMO_BASELINE_*); no Python/MQ5 loader reads them for signal/parity reproduction.
  - QF_History captures in uploads/ are **unique** long demo M1/M5/M15/M30/H1/H4/D1 data (some to 2009); these are not duplicated in quantforge and are the source for LONGRUN parity + future regime/HFT work.
- **Reports:** `reports/LEVEL0_PARITY_REPORT_20260814.md` and `reports/STABILITY_V1_2_2_20260814.txt` are the canonical current result summaries; `reports/V122_PARITY_20260814_2023.json` is the final LONGRUN parity JSON. Earlier V122_PARITY files (1958/2032/1542/2023/2117) are intermediate snapshots of the reconciliation convergence; 1958 and 2032 are byte-identical.

---

## 4. PRESERVATION SETS

### 4.1 Triple V1.2.2 Preservation Set (PROTECTED_NO_DELETE)

| Path | sha256 (truncated) | Role |
|---|---|---|
| `core/triple_v1_2.py` | `df200e401a60…115d` | frozen signal/exit |
| `core/stability.py` | `38bd69305719…7a8b7` | stress/regime/streaks |
| `core/rabbit_hole_guard.py` | `624952db0dcd…bf2b` | brute-force protection |
| `core/engine.py` | `4a62594b24eb…05621` | event-driven broker |
| `core/indicators.py` | `347f98eebcda…1b83fa` | TIA/HT/ATR/HTF align |
| `core/data.py` | `6efc120db554…1d70` | OHLC load/normalize |
| `core/canonical_runs.py` | (see file) | reconciled runs registry |
| `core/execution_lab.py` | | execution lab |
| `core/litefinance_mock.py` | | broker costs |
| `core/acceptance.py`, `validation.py`, `consistency.py`, `demo_gate.py`, `risk.py`, `entry_policy.py`, `entry_quality.py`, `account_tuner.py`, `preflight_pipeline.py`, `strategy.py`, `registry.py`, `source_registry.py`, `smart_journal.py`, `pine_integrity_audit.py` | | supporting modules |
| `MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5` | `0d1351c8a476…d8a0` (20853 B, v1.226) | L1 demo EA |
| `MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level3_RealReadOnly.mq5` | `3e8627cb7ac6…a1848` (19310 B, v1.226) | L3 read-only EA |
| `MT5_DELIVERY/QF_Triple_SR_V1_2_2_VirtualBackfill_LONGRUN.mq5` | `636cb587490a…b118` (9065 B) | LONGRUN canonical MQ5 |
| `MT5_DELIVERY/QF_MultiTF_HistoryCapture.mq5` | `16a16145976d…` | HTF recapture (G-105) |
| `MT5_DELIVERY/QF_MT5_PreflightDataCapture.mq5` | `1d2c70687926…` | broker data capture |
| `MT5_DELIVERY/QF_Triple_SR_V1_2_2_VirtualBackfill.mq5` | `f1e0b8948d98…d5b` | short-window backfill (retained in MT5_DELIVERY as canonical) |
| `MT5_DELIVERY/QF_Triple_SR_V1_2_2_VirtualExecutionMonitor.mq5` | `ad35e5668466…aa0a` | legacy virtual monitor (G-108) |
| `MT5_DELIVERY/QF_Triple_SR_V1_2_2_StrategyTester.mq5` | `6c046268fb9c…` | has known bugs G-101; retained in DELIVERY per D-002 |
| `MT5_DELIVERY/README_INSTALL.txt` | `bbe18c76195f…c962` | install instructions |
| `config/litefinance_xauusd_calibration.json` | `de7c7bc826a5…9cd` | 16 broker constants |
| `config/active_strategy_registry.json` | `216221ba5d22…c78` | active/archived registry |
| `config/paper_demo_candidates_v1.json` | `d77ce0d4d215…602` | candidates |
| `POLICIES.md` | `3ce6bde4083c…b7f` | POL-01..POL-09 |
| `memory/DECISION_LOG.jsonl` | `fa5afdb3be09…2bc` | 38 decisions |
| `memory/PROJECT_MEMORY.md`, `memory/RABBIT_HOLE_REJECTIONS.jsonl` | | memory |
| `journal/hypothesis_queue.csv` | `f7dec6024b08…1d8` | HX-001..008 |
| `journal/SMART_JOURNAL_POLICY.md`, `journal/trade_event_schema.csv` | | journal |
| `data/raw/GOLD m5.txt` | `5f81fd6639ce…5ce8` | **golden 100K M5 set** |
| `data/raw/GOLD m{1,15,30}.txt`, `GOLD h1.txt` | various | HTF validation data |
| `data/collected/longrun_20260814/*_LONGRUN.csv` | `d6802c0bd26e…` (REAL) | **1143-trade canonical parity** |
| `data/collected/{demo,real}_preflight_20260813/QF_Preflight_PERIOD_M5_Rates.csv` | `628c5a68349c…`, `66d343e5012c…` | distinct demo/real feeds |
| `data/collected/{demo,real}_preflight_20260813/QF_Preflight_SymbolAudit.csv` | `d3decacf3770…` | broker symbol audit |
| `data/validated/manifest.json` | | validation manifest |
| `reports/LEVEL0_PARITY_REPORT_20260814.md` | | canonical parity report |
| `reports/STABILITY_V1_2_2_20260814.txt` | | canonical stability |
| `reports/V122_PARITY_20260814_2023.json` | | canonical LONGRUN parity JSON |
| `reports/CRITICAL_AUDIT_20260812.md` | | pivot audit record |
| `research/lab/INDEX.md` + `entries/V1.2.2.md`, `COMP-001..007`, `HX-001`, `HX-008` | | lab index (frozen record) |
| `tools/build_lab_index.py` | `f8777e104c96…a59` | lab tool |
| `PROJECT_OS/*.md` (7 files) | | governance |
| `app.py` | | CLI/dashboard (deferred M1) |
| `README.md`, `docs/*.md` | | top-level docs |

### 4.2 Future-Research Data Preservation Set (RETAIN_FUTURE_VALUE)

| Path | Size | Why retain |
|---|---|---|
| `uploads/QF_History_M1_Rates.csv` | 8.5 MB | unique long demo M1; not in project |
| `uploads/QF_History_M5_Rates.csv` | 8.5 MB | demo M5 extended to 2026-08-14 (LONGRUN source) |
| `uploads/QF_History_M15_Rates.csv` | 8.6 MB | unique long demo M15 |
| `uploads/QF_History_M30_Rates.csv` | 7.9 MB | unique long demo M30 |
| `uploads/QF_History_H1_Rates.csv` | 3.9 MB | unique long demo H1 (to 2009) |
| `uploads/QF_History_H4_Rates.csv` | 1.0 MB | unique long demo H4 |
| `uploads/QF_History_D1_Rates.csv` | 399 KB | unique long demo D1 |
| `uploads/QF_Triple_SR_V1_2_DateRangeBackfill.csv`, `…_HistoricalBackfill.csv` | 40 KB | intermediate parity captures (small; retain) |
| `research/cache/exit_matrix_cache.json` | 515 KB | reproducible cache; speeds future HX runs; small |

### 4.3 Project OS Preservation Set (PROTECTED_NO_DELETE)

Entire `/home/user/quantforge/PROJECT_OS/` directory (196 KB, 7 files). Not a meaningful capacity target.

---

## 5. EXACT DUPLICATE GROUPS (verified by sha256)

38 exact-duplicate groups; recoverable **31.1 MB** in aggregate if one canonical copy per group is kept. The groups with meaningful recoverable size (≥100 KB):

| # | Hash (trunc) | Size | Copies | Canonical (KEEP) | Duplicate (candidate) | Recover |
|---|---|---|---|---|---|---|
| D1 | `8b29a2573205` | 5.8 MB | 2 | `quantforge/data/raw/GOLD m1.txt` | `uploads/GOLD m1.txt` | 5.8 MB |
| D2 | `6e9d9a12c2b4` | 5.8 MB | 2 | `quantforge/data/raw/GOLD m15.txt` | `uploads/GOLD m15.txt` | 5.8 MB |
| D3 | `5f81fd6639ce` | 5.8 MB | 2 | `quantforge/data/raw/GOLD m5.txt` | `uploads/GOLD m5.txt` | 5.8 MB |
| D4 | `795db0cba952` | 5.7 MB | 2 | `quantforge/data/collected/real_preflight_20260813/QF_Preflight_Ticks.csv` | `uploads/QF_Preflight_Ticks.csv` | 5.7 MB |
| D5 | `516144e3b2e3` | 3.4 MB | 2 | `quantforge/data/raw/GOLD m30.txt` | `uploads/GOLD m30.txt` | 3.4 MB |
| D6 | `20dd2fb5bd6f` | 1.7 MB | 2 | `quantforge/data/raw/GOLD h1.txt` | `uploads/GOLD h1.txt` | 1.7 MB |
| D7 | `66d343e5012c` | 1.1 MB | 2 | `quantforge/data/collected/real_preflight_20260813/QF_Preflight_PERIOD_M5_Rates.csv` | `uploads/QF_Preflight_PERIOD_M5_Rates.csv` | 1.1 MB |
| D8 | `76ed8e3bfabe` | 600 KB | 2 | `quantforge/data/raw/XAUUSD_o_M5_…csv` | `uploads/XAUUSD_o_M5_…csv` | 600 KB |
| D9 | `d6802c0bd26e` | 360 KB | 2 | `quantforge/data/collected/longrun_…/REAL_LONGRUN.csv` | `uploads/QF_Triple_SR_V1_2_VirtualBackfill.csv` | 360 KB |
| D10 | `af330a00f2f6` | 334 KB | 2 | `quantforge/data/collected/tester_…/TesterLedger.csv` | `uploads/QF_Triple_SR_V1_2_2_TesterLedger.csv` | 334 KB |
| D11 | `52f67a19f92e` | 202 KB | 2 | `quantforge/data/raw/XAUUSD_o_M15_…csv` | `uploads/XAUUSD_o_M15_…csv` | 202 KB |
| D12 | `ce47e04b69f1` | 101 KB | 2 | `quantforge/data/raw/XAUUSD_o_M30_…csv` | `uploads/XAUUSD_o_M30_…csv` | 101 KB |
| D13 | `9a5d5ddba86f` | 51 KB | 2 | `quantforge/data/raw/XAUUSD_o_H1_…csv` | `uploads/XAUUSD_o_H1_…csv` | 51 KB |
| D14 | `8b21e6d16236` | 28 KB | 2 | `research/indicators/original/CHAMPION.pine` | `uploads/CHAMPION.txt` | 28 KB |
| D15 | `a8407dd93000` | 15 KB | 2 | `research/indicators/original/V8_LIVE.pine` | `uploads/V8 LIVE.txt` | 15 KB |
| D16 | `9b041cad278c` | 14 KB | 2 | `research/indicators/original/V8_BT.pine` | `uploads/V8 BT.txt` | 14 KB |
| D17 | `41b3431748e0` | 12 KB | 2 | `research/indicators/original/Triple_Merged.pine` | `uploads/triple merged.txt` | 12 KB |
| D18–D20 | m5v2 C/B/A pines | ~10 KB each | 2 | `research/indicators/original/m5v2_{A,B,C}.pine` | `uploads/m5v2 {A,B,C}.txt` | ~31 KB |
| D21 | `ad35e5668466` | 8.5 KB | 2 | `MT5_DELIVERY/…_VirtualExecutionMonitor.mq5` | `adapters/mt5/…_V1_2_2_VirtualExecutionMonitor.mq5` | 8.5 KB |
| D22 | `f1e0b8948d98` | 7.9 KB | 2 | `MT5_DELIVERY/…_VirtualBackfill.mq5` | `adapters/mt5/…_V1_2_2_VirtualBackfill.mq5` | 7.9 KB |
| D23 | `1d2c70687926` | 6.3 KB | 2 | `MT5_DELIVERY/QF_MT5_PreflightDataCapture.mq5` | `adapters/mt5/QF_MT5_PreflightDataCapture.mq5` | 6.3 KB |
| D24 | `931f4ec5316c` | 7.3 KB | 2 | `research/indicators/original/M15B_Bollinger_EMA.pine` | `uploads/M15B.txt` | 7.3 KB |
| D25 | `0872677d0a0b` | 6.9 KB | 2 | `research/indicators/original/M15A.pine` | `uploads/M15A.txt` | 6.9 KB |
| D26 | `d3decacf3770` | 1.6 KB | 2 | `data/collected/real_preflight/…_SymbolAudit.csv` | `uploads/QF_Preflight_SymbolAudit.csv` | 1.6 KB |
| D27 | `4882241914a3` | 965 B | 2 | `reports/V122_PARITY_20260812_1958.json` | `reports/V122_PARITY_20260812_2032.json` | 965 B |
| D28 | `798c773be74e` | 367 B | 2 | `data/collected/tester/…_TesterSummary.txt` | `uploads/…_TesterSummary.txt` | 367 B |
| D29 | `df15adb38d87` | 263 B | 2 | `adapters/mt5/TRIPLE_demo_reconciliation_template.csv` | `adapters/mt5/V8_demo_reconciliation_template.csv` | 263 B |
| D30 | `2ce7415ab7e7` | 136 B | 2 | `adapters/mt5/TRIPLE_alert_parity_template.csv` | `adapters/mt5/V8_alert_parity_template.csv` | 136 B |
| D31–D38 | internal uploads dupes (parity_core/order_core/balance_core/00_PROMPT_MASTER/breakthroughs/REVISION_PROTOCOL/DEBUG_AUDIT) | ~35 KB aggregate | 2 | keep one per pair (user's choice) | delete duplicate | ~35 KB |

---

## 6. GENERATED / CACHE / TEMP CANDIDATES

| ID | Path | Size | Why candidate |
|---|---|---|---|
| C1 | `quantforge/research/cache/regime_filter_cache_BUGGY_LOOKAHEAD_20260812.json` | 203 KB | Active code does NOT load it (grep confirmed — only loaded by narrative refs in CRITICAL_AUDIT and REASONING_HANDOFF); forensics G-106 complete; file is a known-lookahead artifact per D-008. |
| C2 | `quantforge/reports/smoke.json` | 6.5 KB | synthetic 2500-row demo, PF 0.70, data_hash="demo" — referenced only in PROJECT_OS registers as registry example. |
| C3 | `quantforge/reports/experiment_11657492ca4e762e.json`, `experiment_cfd3f912680b4f5c.json` | 5.7 KB total | same synthetic demo run as smoke.json (negative-result demonstration). |
| C4 | `quantforge/reports/hx006_fast_retune.json` | 311 B | single-line note "needs WF before promotion" — superseded by HX-008 results. |

**Not proposed for deletion (retain):**
- `research/cache/exit_matrix_cache.json` (515 KB) — actively loaded by `exit_matrix_fast.py`; speeds re-runs; small enough to keep.

## 7. SUPERSEDED / REDUNDANT CANDIDATES

| ID | Path | Size | Why candidate |
|---|---|---|---|
| S1 | `quantforge/data/preflight/QF_Preflight_PERIOD_M5_Rates.csv` + `meta.json` | 1.18 MB | Older ingestion (Jun1–Aug11, ISO timestamps). Superseded by `data/collected/real_preflight_20260813/…_M5_Rates.csv` (Jun1–Aug13, original broker format) and LONGRUN set. **However** `core/preflight_pipeline.py` and `app.py` default to it; keep until code paths are updated to point at collected/real (separate CP, not cleanup). **→ UNRESOLVED_DO_NOT_DELETE in Wave 1.** |
| S2 | `quantforge/data/collected/QF_Triple_SR_V1_2_VirtualBackfill_{DEMO,REAL}_20260813.csv` | 125 KB total | Short-window (142/195 trades) VirtualBackfill from Aug13; superseded by LONGRUN set (1142/1143 trades, parity-locked). No code references; referenced only in historical reports (already written). |
| S3 | `quantforge/data/collected/demo_preflight_20260813/QF_Preflight_Ticks.csv` | 5.2 MB | 76K tick rows; no code path loads these (only used once in reconcile_real_preflight.py tick-sample audit which has finished). Reproducible by re-running `QF_MT5_PreflightDataCapture.mq5` on demo. |
| S4 | `quantforge/data/collected/real_preflight_20260813/QF_Preflight_Ticks.csv` | 5.7 MB | 84K tick rows; same as S3 but for real; byte-duplicated by uploads/QF_Preflight_Ticks.csv (D4). If Wave 1 deletes the uploads copy, retain this one? It has no active code consumer. **Propose Wave 2 (user review) — real tick capture is arguably irreplaceable if not re-runnable.** |
| S5 | `quantforge/data/collected/tester_20260813/QF_Triple_SR_V1_2_2_TesterLedger.csv` + `TesterSummary.txt` | 334 KB + 367 B | StrategyTester output with known bugs G-101; superseded by LONGRUN parity. |
| S6 | `quantforge/REASONING_HANDOFF.md` | 71 KB | Long narrative superseded by PROJECT_OS (7 files, 196 KB). ARCHITECTURE_DECISIONS + OS indexes cross-reference it; safe to remove only after OS indexes are updated (Wave 2). |
| S7 | `quantforge/ARCHITECTURE_DECISIONS.md` | 5.3 KB | Consolidation architecture doc from initial project build; superseded by PROJECT_OS Charter §C and POLICIES.md. OS references it historically; Wave 2. |
| S8 | `quantforge/reports/V122_PARITY_20260812_1958.json`, `…_1542.json`, `…_2023.json`, `…_2117.json` | ~3.8 KB | Intermediate parity convergence snapshots; final is `V122_PARITY_20260814_2023.json`. Note: `…_2032.json` byte-equal to `…_1958.json` (D27). |
| S9 | `quantforge/reports/demo_gate/` (TRIPLE_status.json, V8_status.json) | 3.3 KB total | Status JSONs from V1 demo-gate phase; static snapshots, superseded by LEVEL0_PARITY_REPORT + L1/L3 delivery. |
| S10 | `quantforge/reports/BIAS_VALIDATION_AUDIT_20260811.md`, `PHASE3_4_SUMMARY_20260811.md`, `DATA_GAP_AUDIT_20260811.json`, `LAYER2_*`, `LITEFINANCE_TERMINAL_CALIBRATION_UPDATE_20260808.md`, `MT5_*_EVIDENCE_20260810.md`, `REAL_PREFLIGHT_VS_DEMO_BASELINE_20260811.*`, `exit_matrix_*`, `regime_filter_*`, `hx006_*/hx008_*`, `layer2_account_feasibility_*`, `STRATEGY_CANDIDATE_RANKING.md`, `V8_VS_TRIPLE_EQUAL_WEIGHT_RESEARCH_DOSSIER.md` | ~330 KB aggregate | Intermediate progress/diagnostic reports absorbed by LEVEL0_PARITY_REPORT_20260814.md, STABILITY_V1_2_2_20260814.txt, CRITICAL_AUDIT_20260812.md, and V1.2.2 lab entry. Each has historical value as decision evidence. **Wave 2 (user review), not Wave 1.** |
| S11 | V8 artifacts (entire V8 surface in quantforge except `core/v8_v1_2.py` kept as historical reference) | ~1.3 MB aggregate | `reports/indicator_audits/V8_*` (62 files, ~450 KB), `adapters/pine/V8_*.pine` (3 files, 20 KB), `adapters/mt5/QF_V8_*` (2 files, 14 KB), `research/indicators/{compare_v8_triple,run_v8_*,test_v8_*}.py` (5 files, 24 KB), `research/V8_*.md` (3 files, 8 KB). ARCHIVED candidate; retained as anti-pattern evidence per AP register. **Wave 2 (user review).** |
| S12 | Superseded EA versions in `adapters/mt5/`: V1_2, V1_2_1, V1_3, _deprecated/V1_3_0_RC1 + GUIDEs + SignalAuditEA + DateRangeBackfill + HistoricalBackfill + RolloverBoundaryBackfill + evaluate_demo_gate.py + various GUIDE.md + templates | ~170 KB aggregate | Canonical delivery lives in `MT5_DELIVERY/` (D-002 says do NOT move/edit MT5_DELIVERY **or** adapters/mt5/ without CP). These adapters are historical working copies. **Per D-002 HIGH PRIORITY — DO NOT DELETE in Wave 1.** They are small (170 KB); defer to CP-C-010 lineage-marker CP. |
| S13 | `adapters/pine/Triple_QuantForge_SingleRunner_V1.pine`, `…_V1_1.pine`, `V8_QuantForge_SingleRunner_V1.pine`, `…_V1_1.pine` | 26 KB aggregate | Superseded by the Paper_Strategy.pine and by frozen V1.2.2; L4 Pine is deferred (L4 comes after L3 shadow). Small. Wave 2. |
| S14 | m5v2 A/B/C, CHAMPION, M15A, M15B, triple_merged artifacts (indicator_audits/ + research/indicators/test_*.py + research/indicators/original/ pines) | ~208 KB aggregate | REJECTED/ARCHIVED candidates per INDICATOR_COMPLETION_MATRIX. Pines retained as original source; audits are historical evidence. Small; Wave 2. |

## 8. EXTERNAL-BACKUP-REQUIRED ITEMS (uploads)

| ID | Path | Size | Rationale |
|---|---|---|---|
| U-EXT-1 | `uploads/Screenshot *.png` (65 files) | **11.3 MB** | User-pasted chat screenshots (terminal/chart/UI). Cannot be regenerated; may contain evidence not in text. If user has these locally or doesn't need them, they are the easiest single win; otherwise user should externally back up first. |
| U-EXT-2 | `uploads/20260814.log` | 927 KB | MT5 StrategyTester log (UTF-16). Single captured run; irreplaceable but also not needed for V1.2.2 reproduction. |
| U-EXT-3 | `uploads/*.txt` sweep/engine corpus (249 files) | **22.9 MB** | Pre-frozen-V1.2.2 exploration corpus (v72, eroe, lro, lrc, bias, order_mgmt, ht, trail, parity_core, order_core, balance_core, automated engines, GOLD_V72 rules, etc.). These ARE the raw intellectual history that fed V1.2.2's creation, but: (a) they exist on user's machine as the original chat outputs, (b) none of them are imported or referenced by any canonical quantforge path, (c) V1.2.2's provenance decisions are already recorded in DECISION_LOG, PROJECT_OS, and research/lab/. |
| U-EXT-4 | `uploads/QF_Preflight_Ticks.csv` | 5.7 MB | Byte-duplicate of real_preflight Ticks (S4). If we delete the uploads copy under D4 we still have the data in quantforge. If we want to delete both (S3+S4+D4) user should confirm they can re-capture via PreflightDataCapture EA. |

---

## 9. UNRESOLVED / DO-NOT-DELETE

- `data/preflight/QF_Preflight_PERIOD_M5_Rates.csv` — code defaults to it; needs CP to repoint.
- `adapters/mt5/` entire non-1.2.2 surface — protected by D-002.
- `core/v8_v1_2.py` — archived strategy module; loaded conditionally by canonical_runs; tiny (2.7 KB); keep.
- `app.py` — deferred M1 dashboard; keep (22 KB, negligible).
- `reports/CRITICAL_AUDIT_20260812.md` — pivot audit record; keep.
- `memory/`, `journal/`, `config/`, `tools/`, `docs/`, `core/*.py`, `research/lab/`, `data/validated/` — canonical; do not touch.
- PROJECT_OS — do not target.
- `uploads/QF_History_*.csv` — unique long HTF data; DO NOT delete.
- `uploads/DYNAMIC_QUANTFORGE_CONTINUOUS_UPGRADE_AUDIT_PROMPT.md`, `QUANTFORGE_OS_CONSULTATION_REPLY_AND_REVISED_MASTER_PROMPT.md`, `FINAL_ARENA_NATIVE_PROJECT_OS_PROMPT.md`, `SAFE_QUANTFORGE_WORKSPACE_CAPACITY_CLEANUP_PROMPT.md`, `REVISION_PROTOCOL.md` — current governance specs; keep.

---

## 10. WAVE PROPOSALS

### WAVE 1 — LOWEST RISK (exact duplicates + unreferenced caches + pure temporaries)

All items below are HIGH confidence: hash-verified duplicates (keep canonical), cache not loaded by active code, or synthetic demo junk. Each item's canonical copy is retained with verified path and hash. No external backup required.

| Proposal | Candidates | Size recovered |
|---|---|---|
| **CP-C-019-W1a** | Delete uploads copies of byte-duplicate data files: `uploads/GOLD m{1,5,15,30}.txt`, `uploads/GOLD h1.txt` (D1,D2,D3,D5,D6); `uploads/QF_Preflight_PERIOD_M5_Rates.csv` (D7); `uploads/QF_Preflight_Ticks.csv` (D4); `uploads/XAUUSD_o_{M5,M15,M30,H1}_*.csv` (D8,D11,D12,D13); `uploads/QF_Triple_SR_V1_2_VirtualBackfill.csv` (D9); `uploads/QF_Triple_SR_V1_2_2_TesterLedger.csv` (D10); `uploads/QF_Triple_SR_V1_2_2_TesterSummary.txt` (D28); `uploads/QF_Preflight_SymbolAudit.csv` (D26) | **24.9 MB** |
| **CP-C-019-W1b** | Delete uploads byte-duplicate pine source copies: `uploads/CHAMPION.txt`, `uploads/V8 LIVE.txt`, `uploads/V8 BT.txt`, `uploads/triple merged.txt`, `uploads/m5v2 A.txt`, `uploads/m5v2 B.txt`, `uploads/m5v2 C.txt`, `uploads/M15A.txt`, `uploads/M15B.txt` (D14–D20,D24,D25) | **116 KB** |
| **CP-C-019-W1c** | Delete adapters/mt5 byte-duplicates of MT5_DELIVERY (per D-002 requires CP): `adapters/mt5/QF_MT5_PreflightDataCapture.mq5`, `adapters/mt5/QF_Triple_SR_V1_2_2_VirtualBackfill.mq5`, `adapters/mt5/QF_Triple_SR_V1_2_2_VirtualExecutionMonitor.mq5` (D21,D22,D23) | **22.7 KB** |
| **CP-C-019-W1d** | Delete uploads-internal byte duplicates (keep one copy): `parity_core_v3.txt`, `order_core_v2.txt`, `balance_core_v2.txt`, `parity_core_v2_backup.txt`, `00_PROMPT_MASTER_RECOVERY.txt`, `breakthroughs.txt` (the `.json` is canonical), `REVISION_PROTOCOL.txt` (keep `.md`), `DEBUG_AUDIT_2026-07-24.txt` (keep `.md`) (D31–D38) | **35 KB** |
| **CP-C-019-W1e** | Delete in-project byte-duplicate template CSVs: `adapters/mt5/V8_alert_parity_template.csv`, `adapters/mt5/V8_demo_reconciliation_template.csv` (D29,D30) | **399 B** |
| **CP-C-019-W1f** | Delete buggy lookahead cache not loaded by active code: `research/cache/regime_filter_cache_BUGGY_LOOKAHEAD_20260812.json` (C1) | **203 KB** |
| **CP-C-019-W1g** | Delete synthetic demo junk: `reports/smoke.json`, `reports/experiment_11657492ca4e762e.json`, `reports/experiment_cfd3f912680b4f5c.json`, `reports/hx006_fast_retune.json` (C2,C3,C4) | **13 KB** |
| **CP-C-019-W1h** | Delete byte-duplicate V122 parity snapshot: `reports/V122_PARITY_20260812_2032.json` (D27, same as 1958.json) | **965 B** |

**Wave 1 subtotal: ~25.3 MB recovered.** High confidence, no external backup required, no code changes required.

Projected post-Wave-1: **149 → ~123.7 MB** (already under the 128 MB cap; about 3.5 MB headroom).

### WAVE 2 — REQUIRES USER REVIEW / EXTERNAL BACKUP

| Proposal | Candidates | Size recovered | Requires |
|---|---|---|---|
| **CP-C-020-W2a** | Delete 65 `uploads/Screenshot *.png` | **11.3 MB** | user confirm no evidential need OR local backup |
| **CP-C-020-W2b** | Delete `uploads/20260814.log` (UTF-16 tester log) | **927 KB** | user confirm no future diagnostic need |
| **CP-C-020-W2c** | Delete `quantforge/data/collected/{demo,real}_preflight_20260813/QF_Preflight_Ticks.csv` (S3,S4; W1a already removed the uploads copy) | **10.6 MB** | user confirm can re-capture via PreflightDataCapture EA if ever needed |
| **CP-C-020-W2d** | Delete pre-frozen exploration corpus `uploads/*.txt` except keepers (keepers = 5 OS-spec MDs already listed in §9 + `README_EXPLANATIONS_AND_MANUAL.txt` user may want) — requires user item-by-item or blanket decision. Approx 249 files. | **~22 MB** | user confirm no future reference need OR local backup |
| **CP-C-020-W2e** | Delete short-window VirtualBackfill flats: `data/collected/QF_Triple_SR_V1_2_VirtualBackfill_{DEMO,REAL}_20260813.csv` (S2) | **125 KB** | user confirm LONGRUN supersedes |
| **CP-C-020-W2f** | Delete StrategyTester ledger: `data/collected/tester_20260813/QF_Triple_SR_V1_2_2_TesterLedger.csv` + TesterSummary (S5) (already removed from uploads in W1a) | **334 KB in project** | user confirm G-101 bugs acknowledged |
| **CP-C-020-W2g** | Delete `REASONING_HANDOFF.md` after OS index links updated (S6) | **71 KB** | OS update CP separate |
| **CP-C-020-W2h** | Delete intermediate V122 parity JSONs 1542/2023/2117 + old progress reports (S8,S9,S10) — recommended subset only (keep CRITICAL_AUDIT + LEVEL0 + STABILITY + final V122) | **~350 KB** | user confirm |
| **CP-C-020-W2i** | Delete/review V8 surface in project (S11) — RECOMMEND RETAIN as anti-pattern evidence; V8 is only ~1.3 MB and is the canonical counter-example supporting the Triple V1.2.2 decision (research/V8_TRIPLE_AND_REAL_ACCOUNT_DECISION.md is the decision record) | **0–1.3 MB** | user decision; default KEEP |

**Wave 2 realistic safe pick (a+b+c+e+f): ~23 MB additional** → projected **~101 MB (~79% of 128 MB)** = at the 80% target with headroom for 4-week shadow.

**Wave 2 aggressive pick (add g+h): ~23.5 MB more** → ~100 MB.

**Wave 2 nuclear (add d, the 22 MB sweep corpus): ~45 MB more** → ~79 MB (very comfortable), but requires user to confirm they have originals.

### WAVE 3 — DO NOT DELETE

See §4 preservation sets and §9 unresolved list. Encompasses all canonical code, MT5_DELIVERY, config, OS, golden data, LONGRUN, lab index, stability/parity reports, future-research QF_History_* data, unique HTF captures, and policies/decisions/memory/journal.

---

## 11. PROJECTED RESULT

| Scenario | Recovery | Projected size | % of 128 MB cap | Headroom |
|---|---|---|---|---|
| Current | — | 149 MB | 116% | **-21 MB (over)** |
| Wave 1 only | 25.3 MB | 123.7 MB | 97% | 4.3 MB |
| Wave 1 + W2a+b+c+e+f | 48 MB | 101 MB | 79% | 27 MB (target hit) |
| Wave 1 + W2a+b+c+d+e+f+g+h | ~71 MB | ~78 MB | 61% | 50 MB (very comfortable) |

Shadow headroom requirement: 4 weeks of L1/L3 CSVs. At observed rates (L3 ~1 MB/week Regime.csv + ~200 KB/week Ledger; L1 ~200 KB/week Ledger/Events once enabled) 4 weeks ≈ 6 MB. All scenarios above cover this.

---

## 12. RECOVERY / RESTORE READINESS

- Wave 1 items are all **exact byte duplicates** of retained canonical copies. "Restore" = copy from retained path back to deleted path. Paths and hashes are listed in §5; they will be re-recorded in the Operation Journal at execution time.
- Wave 2 screenshots/log/sweeps: these are user originals; restore requires user's own backup or re-capture from MT5.
- No code changes are made in Wave 1, so functional regression risk is zero.
- Wave 1 requires a one-line update to `PROJECT_OS/04_DATA_RECOVERY_AND_CAPACITY.md` Recovery Journal after deletion (OS-internal, pre-authorized per D-001).

---

## 13. RABBIT-HOLE STATUS

- Did **not** run any project code or install any dependencies.
- Did **not** modify/rename/move/archive any file.
- Did **not** deep-read indicator_audits or research scripts beyond what was needed for reference checks.
- Did **not** compress anything.
- Did **not** resolve S1 (`data/preflight/` repoint) — that is a code-path change requiring a separate CP, not cleanup.
- Did **not** touch `adapters/mt5/` per D-002; W1c is listed but requires explicit CP approval (it is HIGH confidence but still a non-OS project file).
- Stopped at proposals; awaiting user approval commands (§14).

---

## 14. EXACT USER APPROVAL COMMANDS

Reply with one or more of:

```text
APPROVE CLEANUP: CP-C-019-W1a 1     (delete uploads dup data, 24.9 MB)
APPROVE CLEANUP: CP-C-019-W1b 1     (delete uploads dup pines, 116 KB)
APPROVE CLEANUP: CP-C-019-W1c 1     (delete adapters/mt5 dupes of MT5_DELIVERY, 23 KB)  [touches non-OS project files per D-002; needs explicit yes]
APPROVE CLEANUP: CP-C-019-W1d 1     (delete uploads-internal dupes, 35 KB)
APPROVE CLEANUP: CP-C-019-W1e 1     (delete V8 template dupes, 400 B)
APPROVE CLEANUP: CP-C-019-W1f 1     (delete BUGGY lookahead cache, 203 KB)
APPROVE CLEANUP: CP-C-019-W1g 1     (delete synthetic smoke/experiment/hx006, 13 KB)
APPROVE CLEANUP: CP-C-019-W1h 1     (delete 2032 parity duplicate, 1 KB)
APPROVE CLEANUP: CP-C-019-WAVE1 1   (approve ALL of W1a-W1h at once)

APPROVE CLEANUP: CP-C-020-W2a 1     (delete 65 screenshots, 11 MB)
APPROVE CLEANUP: CP-C-020-W2b 1     (delete 20260814.log, 927 KB)
APPROVE CLEANUP: CP-C-020-W2c 1     (delete demo+real Ticks in data/collected, 10.6 MB)
APPROVE CLEANUP: CP-C-020-W2e 1     (delete flat VirtualBackfill 20260813, 125 KB)
APPROVE CLEANUP: CP-C-020-W2f 1     (delete TesterLedger in project, 334 KB)
APPROVE CLEANUP: CP-C-020-W2g 1     (delete REASONING_HANDOFF.md after OS update, 71 KB)
APPROVE CLEANUP: CP-C-020-W2h 1     (delete intermediate parity/progress reports, ~350 KB)
APPROVE CLEANUP: CP-C-020-W2d 1     (delete pre-frozen uploads sweep corpus, ~22 MB) [nuclear, confirm backup]

REJECT CLEANUP: <proposal-id> 1
DEFER CLEANUP: <proposal-id> 1
ANALYZE FURTHER: <proposal-id> 1
```

Approval is valid **only** for the exact paths and hashes listed in this revision (rev 1) of the audit. Any file change invalidates approval per the cleanup protocol.

---

## 15. ONE BOUNDED NEXT ACTION

Wait for user WAVE 1 approval decision. On approval, execute pre-deletion gates (re-hash, confirm canonicals still present), delete exact approved paths, update Recovery Journal, re-measure, and report back with new meter reading. Do not proceed to any project-code change, compile, or shadow work until cleanup is approved, executed, and post-deletion validation passes.
