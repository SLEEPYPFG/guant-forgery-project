# QuantForge Project OS — Data, Recovery, and Capacity
_OS revision: 3 (ONE-MACHINE integration, 2026-08-15). Capacity is a current
preservation risk per D-003; reporting remains ABSOLUTE_SIZE_ONLY. The three
permanent subsystems (Project, OS, Dynamic Continuous Updater) share one
storage budget: OS ≤ 1 MiB soft budget with compaction trigger at 700 KB;
Project source/code/data governed by CP-C-013 Capacity Preservation Proposal._

---

## A. Primary Lifecycle Categories

Exactly four primary artifact retention categories. Every registered artifact
or artifact group is assigned exactly one. Secondary dispositions (ACTIVE,
PARKED, GARAGE_REPAIRABLE, REJECTED, ARCHIVED, SUPERSEDED) are separate
metadata and never move/delete/rename a physical artifact.

| Category | Definition | Examples in this project |
|---|---|---|
| **CORE_BOOTSTRAP** | Minimum files/instructions to rebuild the functioning project and essential workflow. Source, strategies, indicators, risk/order logic, configs, schemas, setup instructions, essential test entry points, Project OS files, data-recovery instructions. Compact; no large datasets. | `core/*.py` (engine/signal/indicators/risk/stability/rabbit-hole), `config/*.json`, `MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5`, `MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level3_RealReadOnly.mq5`, `MT5_DELIVERY/QF_Triple_SR_V1_2_2_VirtualBackfill_LONGRUN.mq5`, `MT5_DELIVERY/README_INSTALL.txt`, `tools/build_lab_index.py`, `POLICIES.md`, `PROJECT_OS/*.md`, `research/lab/INDEX.md`, `adapters/pine/Triple_QuantForge_*.pine` (active ones) |
| **PERMANENT_CANONICAL** | Validated long-term project truth and evidence. Approved decisions, validated baselines, experiment records, data dictionaries, essential strategy versions, validated reports, durable research conclusions. Provenance and validation must support classification. | `memory/DECISION_LOG.jsonl`, `journal/hypothesis_queue.csv`, `config/litefinance_xauusd_calibration.json`, `reports/LEVEL0_PARITY_REPORT_20260814.md`, `reports/STABILITY_V1_2_2_20260814.txt`, `data/raw/GOLD m5.txt` (golden parity M5 set), `data/collected/longrun_20260814/*_LONGRUN.csv`, `research/lab/entries/V1.2.2.md` and COMP-*.md, `data/validated/manifest.json` (when populated) |
| **RETAINED_WORKING_OR_FUTURE** | Useful but non-core: active research, candidate strategies, reusable raw data, staging files, unvalidated reports, temporary results with future value. Tagged with retention reason, related task, last use, review date, recovery/archive plan. | `adapters/mt5/QF_Triple_SR_V1_2_*.mq5` (older versions incl. VirtualBackfill/Preflight/MultiTF), `adapters/mt5/QF_Triple_SR_V1_3_*`, `adapters/mt5/QF_V8_*`, `adapters/pine/V8_*` (archived strategy), `research/**/*.py` (indicator/research scripts), `research/*.md`, `reports/*.json` (intermediate results), `research/cache/*.json`, `reports/indicator_audits/`, `data/raw/XAUUSD_o_*.csv`, `data/raw/GOLD m{1,15,30}.txt` and `GOLD h1.txt`, `data/collected/demo_preflight_20260813/`, `data/collected/real_preflight_20260813/`, `data/collected/tester_20260813/`, `data/preflight/`, `REASONING_HANDOFF.md`, `ARCHITECTURE_DECISIONS.md`, `app.py`, `memory/PROJECT_MEMORY.md`, `memory/RABBIT_HOLE_REJECTIONS.jsonl`, `docs/*.md`, `journal/SMART_JOURNAL_POLICY.md`, `journal/trade_event_schema.csv` |
| **QUARANTINE_OR_JUNK** | Review/deletion candidates only: possible duplicates, caches, reproducible outputs, failed partial exports, stale temporary files, obsolete drafts, superseded reports. Label NEVER means "safe to delete" — means pending dependency, provenance, recovery, and user review. | `adapters/mt5/_deprecated/` (explicitly deprecated folder), `research/cache/regime_filter_cache_BUGGY_LOOKAHEAD_20260812.json` (known-bad cache, G-106), `research/cache/exit_matrix_cache.json` (reproducible; 527 KB), suspected duplicates between `data/preflight/` and `data/collected/demo_preflight_20260813/` (UNVERIFIED until CP), any stray tmp/output files discovered in future batches |

**No automatic assignment** beyond M0. Future batches must assign explicit
lifecycle categories to newly discovered artifacts; do not mass-assign based
on directory names alone.

**Secondary dispositions** (do not affect primary category):
- `ACTIVE` — currently used for the active task.
- `PARKED` — paused but not abandoned.
- `GARAGE_REPAIRABLE` — broken/underperforming with repair path (see 03_ §C.1).
- `REJECTED` — rejected by evidence; retained for record.
- `ARCHIVED` — intentionally retained for historical reference; no active use.
- `SUPERSEDED` — replaced by a newer version; keep until CP approves removal.

---

## B. Recovery and Reconstruction Journal

High-priority irreplaceable/semi-replaceable artifacts only. A full manifest
with hashes for CORE_BOOTSTRAP and PERMANENT_CANONICAL is deferred to CP-C-012.

| Artifact / path | What it is | Source / creator | Regeneration / restore | Irreplaceable? | Recovery priority | Recovery gaps / notes |
|---|---|---|---|---|---|---|
| `core/triple_v1_2.py` | Frozen V1.2.2 Python signal/exit | User/agent-authored source | Cannot auto-regenerate; must be preserved via user workspace snapshot | YES (source) | CRITICAL | If lost, reconstruct from `MT5_DELIVERY/QF_Triple_SR_V1_2_2_*` + parity report; full parity re-lock required |
| `core/stability.py`, `core/rabbit_hole_guard.py`, `core/engine.py`, `core/indicators.py`, `core/data.py` | Core engine modules | Agent-authored source | Source only; cannot regenerate from outputs | YES (source) | CRITICAL | Same reconstruction path as above |
| `MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5` | L1 demo EA | Agent-authored MQL5 | Source | YES | CRITICAL | User must have a copy locally after compile; workspace is canonical source |
| `MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level3_RealReadOnly.mq5` | L3 real read-only EA | Agent-authored MQL5 | Source | YES | CRITICAL | Same |
| `MT5_DELIVERY/QF_Triple_SR_V1_2_2_VirtualBackfill_LONGRUN.mq5` | LONGRUN backfill | Agent-authored MQL5 | Source | YES | HIGH | Required for parity re-lock |
| `config/litefinance_xauusd_calibration.json` | Broker constants | Preflight capture | Can be re-captured via `QF_MT5_PreflightDataCapture.mq5` if MT5 access is available | Semi (regenerable) | HIGH | Re-verification required if re-captured |
| `memory/DECISION_LOG.jsonl` | Decision history | Append-only log | Cannot regenerate | YES | HIGH | No backup outside workspace |
| `journal/hypothesis_queue.csv` | Hypothesis lifecycle | Manual/scripted | Cannot regenerate | YES | HIGH | |
| `research/lab/INDEX.md` + `entries/*.md` | Lab component/experiment records | `tools/build_lab_index.py` + authored cards | Index regenerable from entries; entries are authored | Index semi, entries YES | MEDIUM | Keep entries backed up |
| `reports/LEVEL0_PARITY_REPORT_20260814.md` | Triple parity lock | Generated from parity run | Regenerable by re-running LONGRUN on all three sides (costly: requires MT5 + Python) | Semi (regenerable) | HIGH | Treat as canonical snapshot; regenerate only if inputs change |
| `reports/STABILITY_V1_2_2_20260814.txt` | Stability PASS | `core/stability.py` output | Regenerable from frozen code + data | Semi | MEDIUM | |
| `data/raw/GOLD m5.txt` | Historical M5 golden set | User/uploaded source | Originally uploaded by user; may not be re-obtainable | YES (user-provided) | CRITICAL | If lost, request user re-upload |
| `data/collected/longrun_20260814/*_LONGRUN.csv` | 1143-trade reconciled ledgers | QF LONGRUN MQ5 output copied from `MQL5/Files/` | Re-creatable only by re-running LONGRUN EAs on both demo+real over the 2025-03→2026-08 period (not repeatable; historical data is what it is) | Effectively YES (historical) | CRITICAL | Preserve; these are the parity reference |
| `data/raw/XAUUSD_o_*.csv` | MultiTF captures (M1/M15/M30/H1/H4/D1) | MT5 captures | Re-runnable via `QF_MultiTF_HistoryCapture.mq5` but real H1/H4 only go back to 2018 (not 2009 like demo) | Semi | MEDIUM | G-105: provenance of existing files unverified |
| `/home/user/uploads/QF_History_*_Rates.csv` | MultiTF captures in user area | User uploads | Re-upload or re-capture | YES (user upload area) | MEDIUM | Note: M5 file in uploads was found to be REAL feed per parity analysis |
| `POLICIES.md`, `PROJECT_OS/*` | Governance files | Authored | Authored; if lost must be rewritten | YES (authored) | CRITICAL | This OS is the current canonical |
| `adapters/pine/Triple_QuantForge_*.pine` | L4 Pine scripts | Ported source | Can be re-ported from V1.2.2 logic but parity must be re-verified | Semi | MEDIUM | Deferred (L4 not active) |

**Recovery priority legend:** CRITICAL = project cannot continue without this
file (or the project would silently lose parity truth); HIGH = heavy cost to
regenerate; MEDIUM = regeneration possible but loss inconvenient.

**Biggest recovery gaps at M0:**
1. No automated snapshot/backup mechanism (Arena workspace is the only
   persistence). User should consider keeping a local copy of
   `MT5_DELIVERY/*.mq5` and `core/triple_v1_2.py` outside the workspace.
2. No full sha256 manifest for CORE+PERMANENT sets (deferred to CP-C-012).
3. Real MultiTF provenance not yet audited (G-105).
4. Demo LONGRUN CSV is the only source for demo 1142-trade run; demo account
   history continues to accrete, so re-running produces different date range.

---

## C. Staged Deletion and Archive Control

No automatic deletion or external archival is allowed in any maturity level.

**Staged process for any future cleanup or archive:**

1. **Proposal:** Create a CP listing exact paths, sizes, current lifecycle
   category, proposed new category, evidence of unused/deprecated status,
   expected recovered space.
2. **Dependency / provenance check:** Verify nothing in CORE_BOOTSTRAP or
   PERMANENT_CANONICAL imports, reads, or references the candidates. Use
   grep/read inspections; do not rely on memory.
3. **Recovery verification:** Confirm candidate is either (a) reproducible
   from code+config+data whose hashes are recorded, or (b) backed up by user
   outside the workspace, or (c) explicitly approved for deletion by the user
   with awareness of irrecoverability.
4. **Quarantine (if approval specifies):** Move to a clearly-named
   `_quarantine_YYYYMMDD/` folder within the project (NOT outside the
   workspace) for a grace period.
5. **Explicit final approval:** User must approve irreversible deletion
   bound to exact file list and hashes.
6. **Delete and record:** Delete only after final approval; record operation
   in 02_REGISTERS §H Operation Journal; record recovery consequences.

**Every deletion proposal must state:**
- Positive value (space, clarity, reduced confusion).
- Negative consequences (what cannot be reproduced).
- Space recovered (absolute bytes).
- Dependencies broken.
- Recovery method tested (with result).
- Rollback/grace period.
- Approval required (always YES).

**M0 status (2026-08-15 CAPACITY AUD-004):** First approved deletion executed
under CP-C-019-W1a rev 1 (user approval "APPROVE CLEANUP: W1a"; ticks retained
per user instruction; W1c skipped per D-002 lineage caution). Record of deleted
files with restore source and hash:

| Deleted path (under /home/user) | Size | Restore from (canonical retained) | sha256 prefix |
|---|---|---|---|
| `uploads/GOLD m1.txt` | 6,091,270 | `quantforge/data/raw/GOLD m1.txt` | `8b29a2573205` |
| `uploads/GOLD m5.txt` | 6,063,707 | `quantforge/data/raw/GOLD m5.txt` | `5f81fd6639ce` |
| `uploads/GOLD m15.txt` | 6,090,310 | `quantforge/data/raw/GOLD m15.txt` | `6e9d9a12c2b4` |
| `uploads/GOLD m30.txt` | 3,608,627 | `quantforge/data/raw/GOLD m30.txt` | `516144e3b2e3` |
| `uploads/GOLD h1.txt` | 1,813,785 | `quantforge/data/raw/GOLD h1.txt` | `20dd2fb5bd6f` |
| `uploads/QF_Preflight_PERIOD_M5_Rates.csv` | 1,153,623 | `quantforge/data/collected/real_preflight_20260813/QF_Preflight_PERIOD_M5_Rates.csv` | `66d343e5012c` |
| `uploads/XAUUSD_o_M5_202606010105_202607211355.csv` | 614,871 | `quantforge/data/raw/XAUUSD_o_M5_202606010105_202607211355.csv` | `76ed8e3bfabe` |
| `uploads/XAUUSD_o_M15_202606010100_202607211345.csv` | 206,629 | `quantforge/data/raw/XAUUSD_o_M15_202606010100_202607211345.csv` | `52f67a19f92e` |
| `uploads/XAUUSD_o_M30_202606010100_202607211330.csv` | 103,645 | `quantforge/data/raw/XAUUSD_o_M30_202606010100_202607211330.csv` | `ce47e04b69f1` |
| `uploads/XAUUSD_o_H1_202606010100_202607211300.csv` | 52,400 | `quantforge/data/raw/XAUUSD_o_H1_202606010100_202607211300.csv` | `9a5d5ddba86f` |
| `uploads/QF_Triple_SR_V1_2_VirtualBackfill.csv` | 368,326 | `quantforge/data/collected/longrun_20260814/QF_Triple_SR_V1_2_VirtualBackfill_REAL_LONGRUN.csv` (superset) | `d6802c0bd26e` |
| `uploads/QF_Triple_SR_V1_2_2_TesterLedger.csv` | 342,122 | `quantforge/data/collected/tester_20260813/QF_Triple_SR_V1_2_2_TesterLedger.csv` | `af330a00f2f6` |
| `uploads/QF_Triple_SR_V1_2_2_TesterSummary.txt` | 367 | `quantforge/data/collected/tester_20260813/QF_Triple_SR_V1_2_2_TesterSummary.txt` | `798c773be74e` |
| `uploads/QF_Preflight_SymbolAudit.csv` | 1,653 | `quantforge/data/collected/real_preflight_20260813/QF_Preflight_SymbolAudit.csv` | `d3decacf3770` |
| **Total recovered** | **26,511,335 (25.28 MB)** | all byte-identical or superset copies | — |

Tick files (`QF_Preflight_Ticks.csv` in both locations) RETAINED per user
instruction; adapters/mt5 byte-duplicates of MT5_DELIVERY retained per D-002
pending CP-C-010; no screenshots, sweep corpus, or research .txt files
touched (Wave 2 pending user decision).

Restore method: `cp <canonical_path> <deleted_path>` restores exact bytes (for
the VirtualBackfill, the retained LONGRUN is a 1143-trade SUPERSET that
contains the deleted short window — exact short-window reproduction would
require re-running VirtualBackfill.mq5 over Jun1–Aug13).

Post-W1a measured footprint: /home/user total = **124 MB** (735 files, 341 in
uploads). Project source unchanged (zero non-uploads deletions; zero source /
config / MT5_DELIVERY / OS / data/raw / data/collected / core modifications).

---

## D. Capacity Policy

**Measured footprint post CP-C-019-W1a+W2a+W2d (2026-08-15, absolute):**

| Area | Size | Notes |
|---|---|---|
| `/home/user/quantforge/` (project root) | **44 MB** | unchanged (no project files deleted) |
| `/home/user/uploads/` (user area) | **~46 MB** | 78 files retained: QF_History_* unique HTF data (38 MB), QF_Preflight_Ticks.csv (5.7 MB, retained per user), 20260814.log (927 KB), QF_Triple_SR_V1_2_{DateRange,Historical}Backfill.csv (40 KB), pine source .txt originals (115 KB), OS/prompt MD specs (200 KB), retained protocol/manual/treatise/rule docs (~1.2 MB), breakthroughs.json/.txt + parity/order/balance drafts kept for manual review, 00_PROMPT_MASTER + RECOVERY pair |
| **/home/user/ TOTAL** | **90 MB** | 472 files; ~70% of 128 MB Arena cap (~38 MB headroom); very comfortable for 4-week shadow + new indicator uploads |

Deleted in this second wave (W2a+W2d):
- **W2a**: 65 Screenshot PNGs (~11.3 MB).
- **W2d**: 198 files (~22.4 MB) — sweep outputs, engine drafts, v72 rules, BDIE/EROE/LRO/LRC/LRI outputs, automated script dumps, validation result dumps, 4WAY comparison reports for non-XAUUSD instruments, asymmetric-barbell docs for other metals/indices, layer-test outputs, obsolete engines, and related result/report files.
- **RETAINED per user instruction**: protocol/manual/treatise/rule/framework docs including BACKTEST_RULES.txt, clean_code.txt, validation_framework.txt, CIRCUIT_BREAKER_RULES.txt, INSTITUTIONAL_KILL_SWITCH_AND_CIRCUIT_BREAKER_MANUAL.txt, BIAS_BUG_DETECTION_PROTOCOL.txt, BIAS_BUG_FRAUD_OVERFIT_DETECTION_SYSTEM.txt, CRITICAL_BUG_REPORT_MSI_LOOKAHEAD.txt, plus related protocol/report/manifest/architecture docs (MASTER_CORE_FRAMEWORK_INDEX, MASTER_OPERATIONS_MANUAL, PORTFOLIO_CONSTRUCTION, ACCOUNT_SIZING, INSTITUTIONAL_QUANT_TREATISE, FUTURE_LIVE_ROBOT_ROADMAP, RATING_FRAMEWORK, PIPELINE_V2_1_MANIFEST, PROJECT_MANIFEST/ARCHITECTURE, LIVE_VSCODE_DEPLOYMENT_MANUAL, GOLD_DATA_VALIDATOR_V3, FINANCIAL_MANDATE, INSTRUMENT_RANKING, WORKSPACE_GUARDIAN, NEW_CHAT_PORTABLE_FRAMEWORK, research logs, protocol reports LRC/LRO/LRI/LINREG/ROLLING_POC/M5_7LAYER/V50_VALIDATION/EROE/BDIE/GAP_TEST/DIAGNOSTIC/ORDER_MANAGEMENT/COMPREHENSIVE_GAP_TEST).
- NOT deleted (pending future CP if needed): pine source .txt copies in uploads/ (9 files, 115 KB), internal upload dupe pairs (parity_core/order_core/balance_core/prompt master/breakthroughs/REVISION_PROTOCOL/DEBUG_AUDIT .txt⇄.md pairs — small, deferred).

**Capacity status classification: ABSOLUTE_SIZE_ONLY, PRESERVATION_RISK.**
- Persistence denominator / snapshot cap: **UNKNOWN** (not exposed by Arena in
  this session). Do not fabricate percentages.
- Per D-003, capacity is a **current preservation risk** — combined
  `/home/user/quantforge/` (44 MB) + `/home/user/uploads/` (106 MB) ≈ 150 MB
  absolute, which is near the Arena "best-effort capped around 128 MB or
  10,000 files" soft limit mentioned in platform documentation. This is a
  heuristic, not a measured threshold; treat as risk signal, not hard limit.
- No capacity threshold triggers fire using percentage logic (no denominator).
- Heuristic observation: data dominates (89% of project size). Source code and
  governance are lightweight (~500 KB combined). Largest growth sources are
  preflight tick CSVs (~7 MB/run) and weekly shadow QF_L1_*/QF_L3_* uploads.
- **No rotation / archival / deletion performed or authorized.** A Capacity
  Preservation Proposal (CP-C-013) is prepared as DRAFT and will be presented
  before any mutating action. Meanwhile: do not produce unnecessary large
  outputs; do not duplicate raw CSVs; do not regenerate unchanged reports.

**Largest growth sources (for future monitoring):**
1. `data/raw/` and `data/collected/` — each preflight run adds ~7 MB of tick
   CSVs. Longrun CSVs add ~370 KB per run. Avoid duplicate copies.
2. `reports/indicator_audits/` — 153 small JSONs, cheap individually but
   unbounded if regenerated often.
3. `research/cache/` — 735 KB now; caches are reproducible, can be pruned
   via CP if they grow large.
4. `/home/user/uploads/` — grows as user uploads weekly QF_L1_*/QF_L3_* files
   plus new chat logs/docs.

**Current restrictions (self-imposed at M0, do not relax without CP):**
- Do not duplicate raw data CSVs between `data/raw/`, `data/preflight/`,
  `data/collected/`, and `/home/user/uploads/`. When new QF_* files arrive,
  canonical storage is `data/collected/<batch>/`; symlink-style references by
  path, not copies.
- Do not regenerate unchanged reports.
- Do not create additional raw-export copies when MT5 scripts already write
  to `MQL5/Files/`.
- Project OS text stays under 1 MiB (currently ~30–35 KB).
- Prefer references (paths, IDs, hashes, concise summaries) over copying
  large report content into OS files.

**Next capacity review trigger:** After 4-week shadow completes and four
weekly uploads are received (~4 × 5 MB of new CSVs/logs estimated); or when
project root exceeds 60 MB absolute; whichever comes first.

**Hash-use policy:**
- Hash an artifact if and only if the hash supports (a) identity/bit-exact
  parity (e.g., MT5 delivery, frozen core modules), (b) deduplication
  decisions, (c) recovery/integrity verification, or (d) change detection
  for a CP.
- Do NOT auto-hash every large file (that's I/O and storage churn). At M0,
  MT5_DELIVERY (9 files), governance (8), and configs (3) were hashed — all
  are small, bit-exact-sensitive artifacts. Raw data was NOT hashed this M0
  (deferred to CP-C-012 manifest).
