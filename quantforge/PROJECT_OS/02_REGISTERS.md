# QuantForge Project OS — Registers
_OS revision: 3 (ONE-MACHINE integration, 2026-08-15). Revision 0 initial build;
revision 1 governance D-001..D-010; revision 2 CU-0 baseline continuous-upgrade
audit; revision 3 integrates Project + OS + Dynamic Continuous Updater into one
governed machine and formalizes the three-subsystem permanent loop.
Records are append-only / supersede-only; new entries supersede (not erase)
prior records._

This file is a compact **registry-of-registries**. Where a verified canonical
register already exists in the project, this file records its location, format,
authority, freshness, and limitations — it does NOT duplicate the records.
Where no canonical register exists, a compact Project OS table is started.
Records are append-only / supersede-only; do not silently erase history.

**Revision history:**
- Rev 0 (2026-08-15 00:21 UTC, SESS-2026-08-15-M0BUILD): initial M0 build, 7 files.
- Rev 1 (2026-08-15 00:55 UTC, SESS-2026-08-15-M0B-ROLLOVER): context rollover
  reconciliation + 10 governance decisions applied. No non-OS files modified.

---

## A. Decision Register

**Existing canonical register:** `memory/DECISION_LOG.jsonl` (38 JSONL entries,
first entry 2026-08-10).
- Format: one JSON object per line; keys observed: `date`, `decision`, `reason`.
- Authority: canonical for past decisions; referenced by the Charter and Lab.
- Update mechanism: append a new JSONL line when a decision is finalized;
  include `decision`, `date`, `reason`, and (where applicable) `evidence`,
  `supersedes`, `approval`, `cp_id`.
- Freshness: last entry covers V1.2.2 freeze (2026-08-10) and related phase-4
  decisions. 38 entries through 2026-08-14 per session metadata.
- Limitations: entries prior to 2026-08-10 exist in narrative form in
  `REASONING_HANDOFF.md`; structured JSONL only started 2026-08-10. Some
  entries lack explicit `evidence`/`cp_id`/`approval` fields.
- **Do not** create a parallel decision table in this OS. Future decisions are
  appended to `memory/DECISION_LOG.jsonl`; a future CP may add schema fields
  (`cp_id`, `evidence`, `approval_ref`, `supersedes`).

**M0 note:** Key decisions already in the log (per summary) include V8 archive,
V1.2.2 freeze, level-ladder adoption, parity-lock, POL-01..POL-09, rabbit-hole
guard adoption, stability gates. No new decisions made this M0 session.

---

## B. Evidence and Claim Ledger

Compact project-ledger (no equivalent canonical register exists at project
level — closest is the DECISION_LOG which tracks decisions, not individual
claims). Project OS owns this table initially; future CP may promote it to a
machine-readable ledger.

| Claim ID | Claim | Status | Evidence paths/IDs | Notes |
|---|---|---|---|---|
| CLM-001 | LiteFinance XAUUSD_o: digits=2, point=0.01, tick_value=$1/lot, contract=100oz, min/step lot=0.01, commission $5/deal/lot, EXEMODE=2, FILLING=1, server UTC+3 | VERIFIED | E-003 `config/litefinance_xauusd_calibration.json`; E-004 LONGRUN reconciliation | Confirmed on BOTH demo and real; 16 constants match |
| CLM-002 | Triple V1.2.2 frozen params (Tia52/HT2/4/Mov10/Min20/Atr14/SL16/Act16/Lock1/Delay5/Trig3/Step4/MB72/rollover 20:55 UTC) | VERIFIED | E-002 `reports/STABILITY_V1_2_2_20260814.txt`; E-006 DECISION_LOG freeze entry; `MT5_DELIVERY/README_INSTALL.txt`; L1/L3 input blocks | 100% entry+side parity Python↔Real MQ5 |
| CLM-003 | Python vs Real MQ5 LONGRUN: 1143/1143 entry+side match, max \|ΔPnL\| $0.005 | VERIFIED | E-001 `reports/LEVEL0_PARITY_REPORT_20260814.md` | Exact parity on real M5 feed |
| CLM-004 | Demo vs Real MQ5 LONGRUN: 1137/1142 common trades, max \|ΔPnL\| $31.17, 99.5% within $0.40 friction tol | VERIFIED | E-001 | Demo/real M5 bars diverge 16.2% OHLC; strategy robust |
| CLM-005 | V1.2.2 passes stability gates (top5 20.4%, best month 17.3%, streak 7/$113, stress PF 1.48–1.52, all 5 regimes profitable) | VERIFIED | E-002 | Stress tests PASS |
| CLM-006 | 5-fold historical WF: zero net-negative folds, worst-fold PF 1.04, max DD 13% | PARTIAL | Summary from prior session; WF artifact path not located this M0 | Marked PARTIAL until WF report hash verified |
| CLM-007 | Real-preflight (Jun1→Aug11, median spread $0.22): 184 trades, WR 48.4%, PF 1.36, mo 22.0%, DD 11.9% | PARTIAL | Per prior session summary; reconcile against `data/collected/real_preflight_20260813/` in future batch | Marked PARTIAL |
| CLM-008 | HX-008-B1 confirmation entry (confirm_bars=1, causal): PF 1.64 on historical, but 63% trade filtering → net halved; status PROPOSED alt | VERIFIED | E-007 `research/lab/entries/HX-008_confirmation_entry.md`; `reports/hx008_results.{json,md}` | HX-008 A/C variants REJECTED (hurt PF); B1 is high-conviction/low-freq ALTERNATIVE, not replacement |
| CLM-009 | L3 EA has zero trade-mutation calls | VERIFIED | E-005 M0 grep audit; L3 header comment | grep confirmed no OrderSend/PositionOpen/PositionClose/OrderModify/OrderDelete/CTrade/OrderClose outside comments/Print strings |
| CLM-010 | L1 EA has AllowTrading=false default, 50pt spread cap, 0.01 lot hard cap, kill switch, startup banner | VERIFIED | E-005 L1 header + safety gate inspection | Compile status UNVERIFIED (user must confirm) |
| CLM-011 | Jul/Aug 2026 cooling: ATR $4.4–4.6, PF 1.24–1.31, WR 46.5–48.5% | PARTIAL | Per prior session analysis; source artifact not re-opened this M0 | Regime rotation hypothesis for shadow to confirm/refute |
| CLM-012 | V8 archived (fails balanced DD/PF/TPM) | VERIFIED | E-006 DECISION_LOG first entry 2026-08-10 | V8 artifacts retained in `adapters/pine/V8_*` and `adapters/mt5/QF_V8_*`; do not stack with Triple |
| CLM-013 | 15/18 positive months (real LONGRUN); best +$757; worst −$33 | VERIFIED | E-001 | Monthly distribution per parity report |
| CLM-014 | L1 post-patch compile clean | UNVERIFIED | — | ZeroMemory + MqlRates[1] + ProcessBar rename + closedThisBar + kill switch applied; user must recompile |
| CLM-015 | L3 swap accrual loop is inaccurate vs Python O(1) `_swap_between` | PARTIAL | Remembered as G-104; not re-verified by reading L3 swap code | Deferred to CP; affects multi-day virtual PnL precision, not signals |
| CLM-016 | Real MultiTF CSVs (M1/H1/H4/D1) lost in sandbox reset | PARTIAL | Remembered as G-501; `data/raw/XAUUSD_o_*.csv` files exist (verified in metadata) but their demo/real origin needs audit | Deferred to CP |
| CLM-017 | Dashboard running at http://0.0.0.0:8000 in prior session | UNVERIFIED | Per session summary; `app.py` exists (22 KB) but not started/inspected this M0 | Upgrade deferred to M1 |
| CLM-018 | `data/preflight/QF_Preflight_PERIOD_M5_Rates.csv` duplicates the demo 2026-08-13 preflight capture | CONTRADICTED | Rev-1 sha256 comparison: hash `363038914878…` vs demo `628c5a68349c…` vs real `66d343e5012c…` — three distinct hashes; sizes differ (1.21 MB vs 1.15 MB) | NOT a duplicate; likely an earlier/alternate capture. Retain all three; provenance to be audited in B006. |
| CLM-019 | `research/cache/regime_filter_cache_BUGGY_LOOKAHEAD_20260812.json` is loadable by active code | VERIFIED (NOT loadable by active code) | Rev-1 grep audit: only active reference is `research/indicators/regime_filter_ablation.py` line 38, which loads `regime_filter_cache.json` (NOT the BUGGY file). Only references to the BUGGY filename are in `reports/CRITICAL_AUDIT_20260812.md` (73) and `REASONING_HANDOFF.md` (710), both narrative. | Active code cannot load the BUGGY cache by filename; glob patterns (if added later) could load it, which is why quarantine proposal is prepared (CP-C-015). Immediate poisoning risk LOW. |
| CLM-020 | Pre-OS legacy L1/L3 patches are parity-trusted | UNVERIFIED | Rev-1 record: patches applied by prior agent (INC-002/003/004) — ZeroMemory, MqlRates[1], ProcessBar rename, closedThisBar tracking, kill switch added to L1; L3 delivered with grep-clean trade-mutation calls. Current file hashes match M0-build hashes (proving non-modification during M0) but pre-patch vs post-patch diff is not available in this session. | Behavioral validation UNVERIFIED pending compile + shadow reconciliation. See Legacy Patches section added in §H. |

---

## C. Experiment and Trial Register

**Existing canonical registers:**
- `journal/hypothesis_queue.csv` — hypothesis lifecycle (HX-001..HX-007 observed
  at M0, statuses PROPOSED through PARITY_READY). Format: CSV with columns
  `hypothesis_id,created_utc,candidate_id,observation,evidence_source,proposed_change,
  risk_of_overfit,predeclared_test,holdout_requirement,status,decision,note`.
- `research/lab/` with `INDEX.md` + `entries/*.md` (COMP-001..COMP-007, HX-001,
  HX-008, V1.2.2). 10 entries.
- **These remain canonical.** Do not duplicate experiment records here.

**Project OS maintains only a trial-count governance note** (missing function):
- Historical trial count for the Triple/V8 family: **ESTIMATED** in the low
  hundreds of major parameter/config variations over the project's life
  (narrative references in `REASONING_HANDOFF.md` and uploads docs). Exact
  count: **UNKNOWN** (pre-OS history was not systematically logged).
- **Per governance decision #4:** Trial archaeology does NOT block compilation
  or forward-data collection (shadow). It DOES block defensible DSR/PBO /
  multiple-testing-corrected calculations and must precede any new
  optimization or strategy-selection research. No new sweep/combination
  research is authorized until count is reconstructed and a trial-family
  schema is in place.
- **Rule:** future sessions must track cumulative trials per family in a
  machine-readable way (future CP to define schema; until then, log each new
  HX-* in `journal/hypothesis_queue.csv` and append to `research/lab/`).
- Holdout status for the recent preflight window (Jun1–Aug11 2026):
  **USED_ONCE** for V1.2.2 real-preflight reconciliation and for HX-004..HX-008.
  **PARTIAL/UNKNOWN** contamination for other historical candidates
  (trial-archaeology batch must determine). Until reconstructed, treat this
  window as **contaminated for optimization purposes**; do not tune against it.
- Replacement holdout: subsequent new data generated during the 4-week shadow
  is the next untouched window. Pre-declare any tests against it before analysis.

---

## D. Data and Artifact Registry (selected high-priority entries)

This is not a full file manifest (full manifest requires a CP and tool). It
records canonical/high-value artifacts and their primary lifecycle category
and integrity hash where useful.

| Artifact ID | Path (relative to `/home/user/quantforge/`) | Lifecycle | Purpose | Size | Hash (sha256, truncated to 12) | Notes |
|---|---|---|---|---|---|---|
| ART-001 | `POLICIES.md` | CORE_BOOTSTRAP | Permanent operating policies (POL-01..POL-09) | 5.3 KB | `3ce6bde4083c` | Do not modify without CP |
| ART-002 | `memory/DECISION_LOG.jsonl` | PERMANENT_CANONICAL | Decision history | 31 KB | `fa5afdb3be09` | Append-only |
| ART-003 | `core/triple_v1_2.py` | CORE_BOOTSTRAP | Frozen V1.2.2 Python signal/exit | 3.5 KB | `df200e401a60` | Canonical implementation |
| ART-004 | `core/stability.py` | CORE_BOOTSTRAP | Stability/stress gates | 10 KB | `38bd69305719` | |
| ART-005 | `core/rabbit_hole_guard.py` | CORE_BOOTSTRAP | Pre-research gating | 6.7 KB | `624952db0dcd` | |
| ART-006 | `core/indicators.py` | CORE_BOOTSTRAP | TIA/HT/ATR/HTF alignment | 5.8 KB | (not hashed M0) | |
| ART-007 | `core/engine.py` | CORE_BOOTSTRAP | Backtest engine | 4.5 KB | (not hashed M0) | |
| ART-008 | `config/litefinance_xauusd_calibration.json` | PERMANENT_CANONICAL | Broker constants | 2.2 KB | `de7c7bc826a5` | 16 constants verified demo+real |
| ART-009 | `config/active_strategy_registry.json` | PERMANENT_CANONICAL | Active strategy registry | 1.2 KB | `216221ba5d22` | |
| ART-010 | `MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5` | CORE_BOOTSTRAP | L1 demo trading EA | 20.9 KB | `0d1351c8a476` | Default AllowTrading=false |
| ART-011 | `MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level3_RealReadOnly.mq5` | CORE_BOOTSTRAP | L3 real read-only EA | 19.3 KB | `3e8627cb7ac6` | Zero trade-mutation calls |
| ART-012 | `MT5_DELIVERY/QF_Triple_SR_V1_2_2_VirtualBackfill_LONGRUN.mq5` | PERMANENT_CANONICAL | LONGRUN virtual backfill | 9.1 KB | `636cb587490a` | Parity lock reference |
| ART-013 | `MT5_DELIVERY/README_INSTALL.txt` | CORE_BOOTSTRAP | Install guide + locked params | 4.9 KB | `bbe18c76195f` | |
| ART-014 | `data/collected/longrun_20260814/QF_Triple_SR_V1_2_VirtualBackfill_REAL_LONGRUN.csv` | PERMANENT_CANONICAL | Real LONGRUN 1143-trade ledger | 368 KB | (not hashed M0) | Parity canonical |
| ART-015 | `data/collected/longrun_20260814/QF_Triple_SR_V1_2_VirtualBackfill_DEMO_LONGRUN.csv` | PERMANENT_CANONICAL | Demo LONGRUN ledger | 368 KB | (not hashed M0) | |
| ART-016 | `data/raw/GOLD m5.txt` | PERMANENT_CANONICAL | Historical M5 golden parity set (~100k bars) | 6.1 MB | (not hashed M0) | 100,022 bars Jan22 2025→Jun23 2026, mock spread $0.35 |
| ART-017 | `reports/LEVEL0_PARITY_REPORT_20260814.md` | PERMANENT_CANONICAL | Triple parity lock report | 7.7 KB | (not hashed M0) | E-001 |
| ART-018 | `reports/STABILITY_V1_2_2_20260814.txt` | PERMANENT_CANONICAL | Stability PASS report | 732 B | (not hashed M0) | E-002 |
| ART-019 | `research/lab/INDEX.md` | PERMANENT_CANONICAL | Lab component/experiment index | 1.3 KB | `85e97f1e6909` | Rebuilt by `tools/build_lab_index.py` |
| ART-020 | `journal/hypothesis_queue.csv` | PERMANENT_CANONICAL | Hypothesis lifecycle | 6.9 KB | (not hashed M0) | HX-001..HX-007 |
| ART-021 | `PROJECT_OS/00_CHARTER_AND_PROJECT_MAP.md` | CORE_BOOTSTRAP | Project OS Charter (this OS) | ~10 KB | (post-write) | Do not hand-edit without CP process |
| ART-022 | `REASONING_HANDOFF.md` | RETAINED_WORKING_OR_FUTURE | Narrative session history | 71 KB | `58a40dab44cc` | Long; future CP may compress/supersede with Live Handoff |

**M0-REV1 lifecycle confidence update (per governance decision #5):**
ART-010 (L1), ART-011 (L3), ART-012 (LONGRUN) lifecycle classification is
**CORE_BOOTSTRAP with classification confidence PARTIAL**. Readiness status:
PENDING DEEPER REVIEW AND COMPILATION. The PARTIAL confidence reflects: (a)
full source line-by-line review deferred to B002; (b) L1 post-patch compile
UNVERIFIED (CLM-014); (c) behavioral parity of the patched L1 against Python
canonical UNVERIFIED until LONGRUN or shadow reconciliation; (d) L3 swap
accrual loop accuracy UNVERIFIED (CLM-015, G-104). Do NOT treat a successful
compile as proof of parity or behavioral safety (per decision #10).

| Artifact ID | Path (relative to `/home/user/quantforge/`) | Lifecycle | Purpose | Size | Hash (sha256, truncated to 12) | Notes |
|---|---|---|---|---|---|---|
| ART-023 | `research/cache/exit_matrix_cache.json` | RETAINED_WORKING_OR_FUTURE | Exit matrix sweep cache | 527 KB | (not hashed M0b) | Reproducible; active code writes to `regime_filter_cache.json` (non-buggy) not to this file |
| ART-024 | `research/cache/regime_filter_cache_BUGGY_LOOKAHEAD_20260812.json` | QUARANTINE_OR_JUNK (metadata, not physical) | Known lookahead-contaminated cache (forensics retained) | 208 KB | (not hashed M0b) | NOT loaded by any current .py code (reference audit rev 1); only `reports/CRITICAL_AUDIT_20260812.md` and `REASONING_HANDOFF.md` mention it by filename. Quarantine proposal prepared (CP-C-015, EXPEDITED_DRAFT) but NOT executed. Do NOT delete without CP. |
| ART-025 | `data/preflight/QF_Preflight_PERIOD_M5_Rates.csv` | RETAINED_WORKING_OR_FUTURE | Preflight M5 rates (older/suspected-duplicate set) | 1.21 MB | `363038914878` | SHA-differs from both demo and real 20260813 captures (CLM-018); likely an earlier capture or different range. Retained; do not delete without CP. |
| ART-026 | `data/collected/demo_preflight_20260813/QF_Preflight_PERIOD_M5_Rates.csv` | PERMANENT_CANONICAL | Demo preflight M5 rates | 1.15 MB | `628c5a68349c` | SHA-unique (not duplicate) |
| ART-027 | `data/collected/real_preflight_20260813/QF_Preflight_PERIOD_M5_Rates.csv` | PERMANENT_CANONICAL | Real preflight M5 rates | 1.15 MB | `66d343e5012c` | SHA-unique (not duplicate) |

**Groups not individually listed:**
- `adapters/mt5/_deprecated/`, `adapters/mt5/QF_Triple_SR_V1_2_*` (older
  versions), `adapters/mt5/QF_Triple_SR_V1_3_*`, `adapters/mt5/QF_V8_*` —
  RETAINED_WORKING_OR_FUTURE (historical parity and comparison references).
- `adapters/pine/*.pine` — RETAINED_WORKING_OR_FUTURE (L4 Pine scripts).
- `reports/indicator_audits/` (153 JSONs), `research/cache/*.json`,
  `research/indicators/exit_matrix_cache.json` (527 KB) — RETAINED; cache
  files are reproducible from code+data.
- `data/raw/GOLD m*.txt`, `data/raw/XAUUSD_o_*.csv` — PERMANENT_CANONICAL
  (raw inputs; do not modify).
- `/home/user/uploads/` (outside project root) — user uploads; treat as raw
  input area. Do not move/delete.

---

## E. Incident and Failure Register

No project-owned canonical incident register exists. `memory/RABBIT_HOLE_REJECTIONS.jsonl`
exists (2.4 KB) for rabbit-hole rejections. Incidents tracked here in compact
form until a future CP creates a canonical log.

| Incident ID | Date/session | Type | Affected | Impact | Likely cause | Prevention | Status |
|---|---|---|---|---|---|---|---|
| INC-001 | 2026-08-12 | lookahead bug | HX-004/HX-005 (ER regime filter RC1/RC2) | False 55% WR / 23% mo claim invalidated; corrected WR 51.4% PF 1.66 fails gates; ER filter fails WF | `close[j]` leaked into `open[j]` entry in regime filter code | Causal unit test: enter on `open[j+1]`; HTF last-closed bar policy; POL against same-bar leakage (AP-001) | RESOLVED (HX-004/HX-005 marked INVALID_LOOKAHEAD; V1.2.2 retained) |
| INC-002 | 2026-08-14 | MQL5 compile error | L1 EA | EA fails to compile | `MqlRates r0;` used scalar for CopyRates that expects array | Always use `MqlRates r0[1];` for single-rate CopyRates (AP-008) | FIXED (patch applied; compile UNVERIFIED pending user) |
| INC-003 | 2026-08-14 | MQL5 compile error | L1 EA | EA fails to compile | `MqlTradeRequest req={0};` zero-init not legal for enum fields in strict MQL5 | Use `ZeroMemory(req); ZeroMemory(res);` (AP-007) | FIXED (patch applied) |
| INC-004 | 2026-08-14 | MQL5 naming mismatch | L1 EA | EA fails to link | Function defined as `ProcessClosedBar` but called as `ProcessBar` | Consistent naming; compile catches it | FIXED (renamed to `ProcessBar`) |
| INC-005 | (prior to 2026-08-10) | parameter inflation | V8 | V8 archived | Stacking Triple with V8 risk; post-recalibration fails balanced gates | Do not stack strategies without portfolio/router CP; one-champion-at-a-time policy (AP-021) | RESOLVED (V8 archived; artifacts retained) |

Note: additional narrative incidents exist in `REASONING_HANDOFF.md` and
`reports/CRITICAL_AUDIT_20260812.md`; they are not yet migrated to this
register. Do a future batch to extract canonical incidents.

---

## F. Important Command Register

No project-owned canonical command register exists. Compact listing here:

| Cmd ID | Command / Script | Purpose | Safety class | Approval to run |
|---|---|---|---|---|
| CMD-001 | `python tools/build_lab_index.py` | Rebuild `research/lab/INDEX.md` from entries | PROJECT_EXECUTION (read-only) | Allowed when refreshing lab index; does not trade or mutate strategy code |
| CMD-002 | Run `core/stability.py` (via Python) | Produce stability/stress report for a strategy | PROJECT_EXECUTION | Allowed when evaluating a declared candidate; must record run config+hash |
| CMD-003 | Compile `.mq5` in MetaEditor (F7) | Build MQ5 EAs/scripts | PROJECT_EXECUTION (local, non-Arena) | User performs; zero errors expected after patches |
| CMD-004 | Attach EA to MT5 chart | Load EA onto symbol/TF | HIGH_RISK for L1 (potentially live trades if account is real + AllowTrading=true); READ_ONLY for L3 | L1: demo only, AllowTrading=false default, user explicitly opts in. L3: safe on real (read-only). |
| CMD-005 | Copy `MQL5/Files/QF_L1_*`, `QF_L3_*` to `/home/user/uploads/` | User transfers weekly reconciliation artifacts | READ_ONLY_METADATA | User performed; required weekly during shadow |
| CMD-006 | `python research/reconcile_v122_backfill.py` | Reconcile Python vs MQ5 backfill CSV | PROJECT_EXECUTION | Allowed for reconciliation; requires new CSV upload |
| CMD-007 | `python research/indicators/hx008_pullback_confirmation.py` | HX-008 confirmation entry test | PROJECT_EXECUTION | Complete (A/C REJECTED, B1 PROPOSED); do not re-run without new hypothesis declaration |

**No commands in this register are auto-approved to run now.** Running any
project code during/after M0 requires a CP and user approval.

---

## G. Batch and Coverage Register

| Batch ID | Purpose | Files | Size | Status | Findings | Unknowns |
|---|---|---|---|---|---|---|
| B000 | Whole-project metadata inventory | All 385 in `/home/user/quantforge/` | 44 MB | COMPLETE | Tree map, sizes, counts, extensions captured (see Charter §C and Build Report §7) | Deep content not read for most dirs |
| B001 | MT5_DELIVERY priority review | 9 files (7 EAs/scripts + VirtualExecutionMonitor + README_INSTALL) | 116 KB | PARTIALLY_REVIEWED | L1/L3 headers inspected; safety gates confirmed; L3 grep-clean; hashes recorded; README confirms V1.2.2 params | Full line-by-line review of L1/L3 not done; StrategyTester/VirtualBackfill files not deeply read |
| B002 | Core bootstrap modules (`core/`) | 25 .py files | 161 KB | PLANNED | — | Not yet started; required for source-of-truth on implementation details |
| B003 | Governance and lab (`POLICIES.md`, `memory/`, `journal/`, `research/lab/`, `config/`) | ~20 files | ~60 KB | PARTIALLY_REVIEWED | Heads of key files inspected; hashes recorded; schemas noted | Full schema audit and entry-level review pending |
| B004 | Long-run reconciled data (`data/collected/longrun_20260814/`) | 2 CSV ledgers | 736 KB | PLANNED | — | Schema/column audit pending |
| B005 | Parity/stability reports (`reports/LEVEL0_*`, `reports/STABILITY_*`, `reports/V122_PARITY_*.json`) | ~10 files | ~25 KB | PARTIALLY_REVIEWED | Head of parity report + stability report read | Deep parity JSONs not cross-checked |
| B006 | Raw data (`data/raw/`) | 10 files (TXT+CSV) | ~31 MB | INVENTORIED_ONLY | File sizes and date ranges noted | No schema/consistency validation |
| B007 | Adapters legacy tree (`adapters/mt5/`, `adapters/pine/`) | 42 files | 284 KB | INVENTORIED_ONLY | Legacy/superseded status identified; deprecated folder noted | Lineage of superseded versions not mapped |
| B008 | Research and experiments (`research/` minus lab) | ~65 files | ~1.3 MB minus cache | INVENTORIED_ONLY | HX-008 and exit_matrix/regime_filter noted; BUGGY lookahead cache file flagged | Full review not done; cache files are reproducible |
| B009 | Top-level reports (non-indicator-audits) | ~35 files | ~1.5 MB | INVENTORIED_ONLY | Critical audit, bias audit, candidate dossiers exist | Not deeply read |
| B010 | Indicator audit JSONs (`reports/indicator_audits/`) | 153 files | 8 KB block (estimated small) | INVENTORIED_ONLY | Likely generated per-indicator audit outputs | Content/format not checked |
| B011 | `/home/user/uploads/` (outside project tree) | ~150 files (TXT/MD/CSV/LOG) | 106 MB | INVENTORIED_ONLY | Historical docs/prompts/chat logs; many are user-provided reference | No bulk reads; POL-01 25-file chunk rule applies |
| B012 | App/dashboard (`app.py`) | 1 file | 22 KB | NOT_INVENTORIED | Dashboard exists; state unknown | Review deferred to M1 |

**Coverage summary:** COMPLETE (metadata): 100% of project tree. PARTIALLY_REVIEWED:
B001, B003, B005. INVENTORIED_ONLY: B000-result remainder (B004, B006, B007, B008, B009, B010, B011).
NOT_INVENTORIED deep: B012.

---

## H. Operation and Idempotency Journal

| Op ID | Session | Action | Affected paths | Status | Output hash/state | Validation |
|---|---|---|---|---|---|---|
| OP-001 | SESS-2026-08-15-M0BUILD | M0 preflight (check existing OS/conflicts) | `/home/user/quantforge/` | COMPLETED | Verified no OS/ or PROJECT_OS/ existed | ls -la |
| OP-002 | SESS-2026-08-15-M0BUILD | Whole-project metadata inventory | `/home/user/quantforge/` | COMPLETED | 385 files, 44 MB measured | find/du |
| OP-003 | SESS-2026-08-15-M0BUILD | Create PROJECT_OS folder | `PROJECT_OS/` | COMPLETED | Empty folder created | mkdir -p |
| OP-004 | SESS-2026-08-15-M0BUILD | Selective verification of governance assets | `POLICIES.md`, `memory/DECISION_LOG.jsonl`, `research/lab/INDEX.md`, `core/stability.py`, `core/rabbit_hole_guard.py`, `MT5_DELIVERY/*`, configs | COMPLETED | Heads read; no mutations | sha256sum + head/grep |
| OP-005 | SESS-2026-08-15-M0BUILD | Hash MT5_DELIVERY/ + key governance | MT5_DELIVERY (9), governance (8), configs (3) | COMPLETED | SHA256 recorded in §D | sha256sum |
| OP-006 | SESS-2026-08-15-M0BUILD | Write 7 OS files | `PROJECT_OS/00..05`, `OS_BUILD_REPORT.md` | IN_PROGRESS → COMPLETED | Files written (this is the last batch) | File existence + size under budget |

Only one session (SESS-2026-08-15-M0BUILD) has been an active Project OS writer
before this rev-1 update. No prior IN_PROGRESS operations were found. No retries required.

**Rev-1 (M0b) operations added:**

| Op ID | Session | Action | Affected paths | Status | Output hash/state | Validation |
|---|---|---|---|---|---|---|
| OP-007 | SESS-2026-08-15-M0B-ROLLOVER | Context rollover preflight (check PROJECT_OS/ and OS/ locations) | PROJECT_OS/, OS/ | COMPLETED | PROJECT_OS/ exists (7 files, 140 KB); OS/ does not exist; no conflict | ls -la |
| OP-008 | SESS-2026-08-15-M0B-ROLLOVER | Hash-compare suspected duplicate 1.2 MB preflight CSVs | `data/preflight/QF_Preflight_PERIOD_M5_Rates.csv`, `data/collected/demo_preflight_20260813/...`, `data/collected/real_preflight_20260813/...` | COMPLETED | Three distinct hashes → NOT duplicates | sha256sum |
| OP-009 | SESS-2026-08-15-M0B-ROLLOVER | Reference/glob audit for BUGGY lookahead cache | `research/cache/*.json`, all .py/.md/.mq5 | COMPLETED | No active code loads the BUGGY file; narrative references only | grep |
| OP-010 | SESS-2026-08-15-M0B-ROLLOVER | Apply 10 governance decisions as OS-only updates | PROJECT_OS/00..05, OS_BUILD_REPORT | IN_PROGRESS → COMPLETED | Rev-1 markers added; records appended | Post-edit size; no non-OS files touched |
| OP-011 | SESS-2026-08-15-CAPACITY | Read-only capacity preservation audit + approved Wave 1a+W2a+W2d deletion | `uploads/` 277 files total (14 W1a dup data + 65 W2a Screenshot PNGs + 198 W2d sweep/engine/results/other txt); PROJECT_OS/02_REGISTERS.md + 04_DATA_RECOVERY_AND_CAPACITY.md (OS-internal update) | COMPLETED | 59.0 MB recovered; workspace 149→90 MB; 748→472 files; uploads 355→78 files; W1c skipped per D-002; Ticks retained per user; protocol/manual/treatise/rule docs RETAINED per user whitelist (BACKTEST_RULES/clean_code/validation_framework/CIRCUIT_BREAKER/KILL_SWITCH/BIAS_BUG_DETECTION/CRITICAL_BUG + related protocol/report/manifest docs); zero project/source/data/MT5_DELIVERY/core/config/memory/journal files touched; all 10 anchor hashes verified identical post-deletion | Pre-deletion hash-gate PASS; post-deletion canonical existence re-verified; Recovery Journal updated |

**Pre-Project-OS legacy patches record (per governance decision #7):**
The following patches to L1/L3 MQ5 were applied by prior agent sessions BEFORE
the Project OS existed. Approval history is partial. Current hashes (below)
match the M0-build hashes recorded at OP-005 and again at OP-007, proving
no modification during M0 or M0b. Compile status and behavioral validation
remain UNVERIFIED pending user compile and shadow reconciliation.

| Legacy Patch ID | File (path under MT5_DELIVERY/) | Reported change | Reported reason | Current hash (post-patch) | Approval history | Compile status | Behavioral validation |
|---|---|---|---|---|---|---|---|
| LP-001 | `QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5` | Replace `MqlTradeRequest req={0}; MqlTradeResult res={0};` with `ZeroMemory(req); ZeroMemory(res);` in 3 places (lines 140, 168, 196 per INC-003) | MQL5 strict-mode compile error on enum zero-init (INC-003) | `0d1351c8a476…` | PARTIAL: applied in prior turn per reported compiler feedback; no formal CP (pre-dates OS) | UNVERIFIED (user must compile) | UNVERIFIED (shadow/parity reconciliation) |
| LP-002 | `QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5` | Replace `MqlRates r0;` with `MqlRates r0[1];` at CopyRates destination (per INC-002) | MQL5 strict-mode compile error (array required) (INC-002) | `0d1351c8a476…` | PARTIAL (same turn as LP-001) | UNVERIFIED | UNVERIFIED |
| LP-003 | `QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5` | Rename defined/used `ProcessClosedBar` to `ProcessBar` to match call site (per INC-004) | Linker/name mismatch (INC-004) | `0d1351c8a476…` | PARTIAL | UNVERIFIED | UNVERIFIED |
| LP-004 | `QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5` | Add `closedThisBar` tracking; reject same-bar re-entry; add `SIGNAL_REJECT_EXIT_SAME_BAR`; set `gLastBar=r[n-1].time` at end | Prevent same-bar re-entry after exit (parity correctness) | `0d1351c8a476…` | PARTIAL (pre-OS) | UNVERIFIED | UNVERIFIED (core logic change; needs LONGRUN parity re-check) |
| LP-005 | `QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5` | Add kill switch: if `InpAllowTrading=false` while in position → market exit on next tick | Safety gate requested by governance | `0d1351c8a476…` | PARTIAL (pre-OS) | UNVERIFIED | UNVERIFIED (should be tested in demo before enabling) |
| LP-006 | `QF_Triple_SR_V1_2_2_Level3_RealReadOnly.mq5` | Delivered as grep-clean read-only EA (zero trade-mutation calls); logs per-trade regime metadata (ATR, spread, session, MFE, extension) to QF_L3_Ledger.csv + QF_L3_Regime.csv | L3 shadow EA per level ladder | `3e8627cb7ac6…` | PARTIAL (pre-OS); grep re-verified at OP-004 | UNVERIFIED | UNVERIFIED (swap loop G-104; signal parity not yet re-locked against LONGRUN) |

**Important:** Matching pre/post-M0 hashes prove the files were NOT modified
during M0 or M0b. They do NOT prove the patches themselves are correct,
compile, or produce parity behavior. Compile and shadow reconciliation are
the next validations.

---

## I. Session Trace and Quality Register

**CONTEXT_SOURCE values** (per governance decision #9):
- `CURRENT_CONTEXT` — state verified in this session by direct inspection.
- `PLATFORM_CONTINUATION_SUMMARY` — state from the platform-provided continuation summary (treated as hypothesis, not fact, until verified).
- `USER_SUPPLIED_SUMMARY` — state from user-provided summary text.
- `PROJECT_OS_ONLY` — state inferred from the Project OS files (no direct file inspection).
- `UNKNOWN` — state not determinable.

Every session row records CONTEXT_SOURCE for the state it relied on. Model
identity is always `UNKNOWN_ARENA_ORCHESTRATOR` when hidden by the platform;
we do not guess, compare, or attempt to identify the model.

| Session ID | Active task | OS rev | Agent/model | CONTEXT_SOURCE | Batches reviewed | Artifacts created | Decisions | Failures | Quality result | Next action |
|---|---|---|---|---|---|---|---|---|---|---|
| SESS-2026-08-15-M0BUILD | M0 OS build | 0 | UNKNOWN_ARENA_ORCHESTRATOR | CURRENT_CONTEXT | B000, B001 (partial), B003 (partial), B005 (partial) | PROJECT_OS/ 7 files | None (M0 governance-only) | None | SELF_ASSESSED: PASS_WITH_LIMITATIONS (L1 compile UNVERIFIED; most batches INVENTORIED_ONLY) | Session SESS-2026-08-15-M0B-ROLLOVER (governance updates) |
| SESS-2026-08-15-M0B-ROLLOVER | Context rollover reconciliation + 10 governance decisions applied | 1 | UNKNOWN_ARENA_ORCHESTRATOR | PLATFORM_CONTINUATION_SUMMARY (verified against CURRENT_CONTEXT) | B000 re-verify, B001 deep-hash re-verify, B008 cache-reference audit, duplicate-CSV hash audit | PROJECT_OS rev-1 updates to 02_REGISTERS.md, 03_PROPOSALS_AND_RABBIT_HOLES.md, 04_DATA_RECOVERY_AND_CAPACITY.md, 01_LIVE_HANDOFF.md, OS_BUILD_REPORT.md | 10 governance decisions recorded as D-001..D-010 (see Charter §A addendum) | None (rollover reconciled cleanly; no contradictions found) | SELF_ASSESSED: PASS | User compiles L1+L3 per compile block in updated Handoff |

---

## J. Whole-Machine Audit Map (CU baseline 2026-08-15)

Rotating per-domain coverage map for continuous-upgrade audits. Domains are
defined in `uploads/DYNAMIC_QUANTFORGE_CONTINUOUS_UPGRADE_AUDIT_PROMPT.md` §10
and initialized from M0/CU-0 evidence. Coverage status values match §G
(`NOT_INVENTORIED`/`INVENTORIED_ONLY`/`PARTIALLY_REVIEWED`/`REVIEWED`/`BLOCKED`/
`OUT_OF_SCOPE`).

| Dom ID | Domain | Last meta | Last deep | Coverage | Evidence IDs | Unresolved risks | Next trigger | Priority | Relevant batches |
|---|---|---|---|---|---|---|---|---|---|
| J-00 | **Machine Health (all three subsystems)** | 2026-08-15 | 2026-08-15 | REVIEWED (rev3) | AUD-003, D-001..D-010, CU protocol §I | None acute; OS at 185 KB (under 1 MiB budget, compaction trigger at 700 KB) | Every session (ROLLCALL); T1 always | P0 (precondition) | OS |
| J-01 | Governance / Project OS | 2026-08-15 | 2026-08-15 | REVIEWED (OS itself) | OP-001..OP-011, D-001..D-010, AUD-003 | Compaction needed after ~500 KB of register growth (CP-C-018) | Next CP or T2 subject closure | P2 | B003, OS |
| J-02 | Architecture / source layout | 2026-08-15 | — | INVENTORIED_ONLY | B000 | adapters/mt5/ parallel copies (CP-C-010); legacy _deprecated/; app.py role unclear | CP-C-010 prep; B002 | P1 (lineage confusion) | B002, B007, B012 |
| J-03 | Core engines / functions | 2026-08-15 | — | INVENTORIED_ONLY | B000 heads | No deep code review; drift from frozen V1.2.2 not audited | B002 deep batch | P1 (source-of-truth) | B002 |
| J-04 | Strategy / indicators / entries / exits / regimes | 2026-08-15 | 2026-08-15 (params only) | PARTIALLY_REVIEWED | E-001, E-002, CLM-002, lab INDEX | HX-008-B1 only PROPOSED alt; ER filter REJECTED; Jul/Aug cooling HYPOTHESIS | Shadow data to confirm regime rotation | P2 | B002, B008 |
| J-05 | Risk / sizing / exposure / order mgmt | 2026-08-15 | — (header-level on L1) | PARTIALLY_REVIEWED | L1 header inspection; CLM-010 | Kill-switch / spread-cap / lot-cap not execution-tested | After L1 demo attach (T3) | P1 (live safety) | B001 post-compile |
| J-06 | MT5/MQL5 delivery | 2026-08-15 | 2026-08-15 | PARTIALLY_REVIEWED | B001, LP-001..006 | L1 compile UNVERIFIED; L3 swap G-104; StrategyTester G-101; legacy copies in adapters/mt5/ | User compile (next action) | P0/P1 | B001 |
| J-07 | Python↔MQ5 parity / execution semantics | 2026-08-15 | 2026-08-15 (LONGRUN report only) | PARTIALLY_REVIEWED | E-001 parity report | Only LONGRUN parity locked; post-patch L1 parity not re-verified | After compile: demo→Python reconciliation | P1 | B005, B004 |
| J-08 | Data lineage / schemas / provenance | 2026-08-15 | 2026-08-15 (CU-0 hashes) | PARTIALLY_REVIEWED | CLM-018, ART-025/026/027, upload↔raw duplicate (CLM-021) | data/preflight/ CSV provenance vs collected/; XAUUSD_o_*.csv in data/raw demo vs real not audited (G-105) | CP-C-013 Capacity Preservation; B006 deep | P2 | B006 |
| J-09 | Research / trials / holdouts | 2026-08-15 | — | INVENTORIED_ONLY | hypothesis_queue.csv, lab/INDEX | Trial count ESTIMATED (blocking DSR/PBO per D-004); Jun1–Aug11 window contaminated for optimization | CP-C-014 trial archaeology | P2 | B008, B011 |
| J-10 | Tests / validation / regression | 2026-08-15 | — | NOT_INVENTORIED (no tests/ dir exists) | — | No regression test suite exists; current validation is script/report-driven | Future M1/M2 maturity | P3 | B002, B008 |
| J-11 | Scripts / automation / pipelines | 2026-08-15 | — | INVENTORIED_ONLY | B000; tools/build_lab_index.py | No ingestion/promotion/os_check tools yet (candidates CP-C-007/011) | M1 CP wave | P3 | B002, B012 |
| J-12 | Monitoring / dashboard / operator workflow | 2026-08-15 | — | NOT_INVENTORIED | app.py (22 KB) sighted only | Dashboard state UNKNOWN; no live monitoring | CP-C-009; after shadow | P3 | B012 |
| J-13 | Dependencies / config / environment / commands | 2026-08-15 | 2026-08-15 (config heads) | PARTIALLY_REVIEWED | config/*.json; 16 broker constants VERIFIED per CLM-001 | requirements.txt NOT present (no install in M0 scope); pandas/numpy assumed | M1 batch | P3 | B002, B003 |
| J-14 | Security / secrets / untrusted content | 2026-08-15 | 2026-08-15 (L3 grep) | PARTIALLY_REVIEWED | L3 grep-clean (CLM-009); Charter secret rule | No credentials/keys observed in OS or headers; full-project secret scan not done | On credential-use CP (M4) | P2 | B011 |
| J-15 | Recovery / manifests / backups | 2026-08-15 | 2026-08-15 (top artifacts) | PARTIALLY_REVIEWED | Recovery Journal 04_ §B | No full CORE+PERMANENT manifest (CP-C-012); no external backup | CP-C-012 | P2 | B004 |
| J-16 | Workspace capacity / duplicates / persistence | 2026-08-15 | 2026-08-15 (CU-0 hash sweep) | PARTIALLY_REVIEWED | OP-008, CLM-018/021, DUPLICATE TABLE below | PRESERVATION_RISK per D-003; no project-internal bulk duplicates; 23.7 MB upload↔raw GOLD TXT duplicates are user-space | CP-C-013 Capacity Preservation (P1) | P1 (capacity risk) | B004, B006 |
| J-17 | Documentation / decisions / incidents / handoff | 2026-08-15 | 2026-08-15 (heads) | PARTIALLY_REVIEWED | POLICIES, DECISION_LOG, REASONING_HANDOFF (71 KB) | Narrative handoff long; DECISION_LOG schema minimal (CP-C-001); incidents partially migrated | CP-C-001, CP-C-002 | P3 | B003 |
| J-18 | Dead / orphaned / deprecated / ambiguous files | 2026-08-15 | 2026-08-15 (hash sweep) | PARTIALLY_REVIEWED | adapters/mt5/_deprecated/, BUGGY cache (CLM-019), parallel MQ5 copies | adapters/mt5 parallel copies not dead (used as historical parity); do not remove | CP-C-010 lineage marker | P2 | B007 |


---

## K. Audit Run Record (CU)

Compact records per continuous-upgrade trigger. One row per audit run.

| Audit ID | Trigger / Type | Session | CONTEXT_SOURCE | Scope / batches | Deltas | Findings | Proposals | Next action |
|---|---|---|---|---|---|---|---|---|
| AUD-000 | M0 Build Report | SESS-2026-08-15-M0BUILD | CURRENT_CONTEXT | B000+B001 partial+B003/B005 partial | Project OS created (7 files, 140 KB) | 22 ART artifacts, 20 CLM claims, 5 INC, 10 CP-C backlog, 8 Garage/15 AP entries | None (OS built; project untouched) | User compiles L1+L3 |
| AUD-001 | T1 Rollover (user message with D-001..D-010) | SESS-2026-08-15-M0B-ROLLOVER | PLATFORM_CONTINUATION_SUMMARY + CURRENT_CONTEXT | Reconcile OS, hash-check 28 anchor files, duplicate-CSV hash, cache grep audit | OS rev1 updates (160 KB); LP-001..006 Legacy Patches; CONTEXT_SOURCE column added; D-001..D-010 decisions; EXPEDITED ERRATA class | CLM-018 duplicate refuted (3 distinct CSVs); CLM-019 BUGGY cache not loaded by active code; CLM-020 legacy patches recorded | CP-C-010 (HIGH), CP-C-013 Capacity Preservation, CP-C-014 Trial Archaeology, CP-C-015 Cache Marker | Compile L1+L3 (bounded, rev1) |
| AUD-002 (CU-0) | T7 explicit `AUDIT: BASELINE_CONTINUOUS_UPGRADE` (user's prompt) | SESS-2026-08-15-CU0 | USER_SUPPLIED_SUMMARY + CURRENT_CONTEXT | B000 metadata re-verify; rotating audit map init; B013 data redundancy deep hash-audit (adapters/mt5↔MT5_DELIVERY, raw↔uploads, preflight↔collected, reports parity JSONs, indicator_audits console-pairs, templates, caches, pine↔original, zero-byte files) | OS rev2 (CU protocol + audit map); no non-OS files created/modified | See below (K.1); P1 capacity risk confirmed; project-internal duplicates small (~24 KB); cross-area (raw↔uploads) GOLD duplicates = 23.7 MB (user upload area, not in project) | CP-C-013 refueled with duplicate evidence; CP-C-016 V122 parity dedup; CP-C-017 template dedup; CP-C-010 re-scoped (adapters/mt5 duplicates = byte-copies of MT5_DELIVERY, not just lineage confusion) | User compiles L1+L3 (unchanged priority; audit CPs wait for post-shadow or parallel CP turn) |
| AUD-003 (CU-1) | T6 maturity (M0→rev3 permanent-machine integration) | SESS-2026-08-15-CU1-INTEGRATE | USER_SUPPLIED_SUMMARY + CURRENT_CONTEXT | Charter three-subsystem constitution; Handoff ROLLCALL; Protocol §A wrapper; audit map refresh | OS rev3 (ONE-MACHINE); 184→~200 KB OS; zero non-OS changes | Three-subsystem permanent loop formalized; rollcall mandatory; triggers always-on; 1 MiB OS budget preserved with compaction trigger at 700 KB | CP-C-018 (OS compaction playbook) drafted as P3 backlog item | User compiles L1+L3 (next action unchanged; integration is internal OS only) |
| AUD-004 (CAPACITY) | T7 explicit `AUDIT: FULL_SYSTEM` capacity triage per `SAFE_QUANTFORGE_WORKSPACE_CAPACITY_CLEANUP_PROMPT.md` | SESS-2026-08-15-CAPACITY | CURRENT_CONTEXT | Whole-workspace metadata inventory; whole-workspace sha256 duplicate scan (38 groups); reference/dep checks; W1a deletion executed (user-approved); OS Recovery Journal + capacity table updated | 25.28 MB recovered from uploads/ byte-duplicates; workspace 149 MB → 124 MB (735 files); PROJECT_OS/04 updated; zero project/source/MT5_DELIVERY/data/raw/data/collected/core/OS files modified | See CAPACITY_PRESERVATION_AUDIT_20260815.md; 14 uploads data files deleted (all byte-duplicates with retained canonicals); Ticks retained per user instruction; W1c skipped per D-002; Wave 2 pending user decision (screenshots W2a, 20260814.log W2b, sweep corpus W2d) | Wave-2 proposals documented in audit doc (W2a screenshots 11.3 MB, W2b log 927 KB, W2c demo+real Ticks 10.6 MB — RETAINED per user, W2d pre-frozen corpus 22.8 MB, W2e/W2f flat VirtualBackfill+Tester ~460 KB) | User decides Wave 2; OR compile L1+L3 per bounded next action |

### K.1 CU-0 Duplicate / Junk Findings (VERIFIED with hashes)

**DUPLICATE (byte-identical, within `/home/user/quantforge/` project):**

| Group | Files | Size each | Redundant bytes | Status / recommendation |
|---|---|---|---|---|
| DUP-P-01 | `MT5_DELIVERY/QF_Triple_SR_V1_2_2_VirtualExecutionMonitor.mq5` ⇄ `adapters/mt5/QF_Triple_SR_V1_2_2_VirtualExecutionMonitor.mq5` | 8,701 | 8,701 | Both byte-identical (`ad35e5668…`). MT5_DELIVERY is canonical; adapters copy is a retained parallel. CP-C-010 will add lineage doc + `_DO_NOT_COMPILE` marker; do NOT delete yet (parity reference). |
| DUP-P-02 | `MT5_DELIVERY/QF_Triple_SR_V1_2_2_VirtualBackfill.mq5` ⇄ `adapters/mt5/QF_Triple_SR_V1_2_2_VirtualBackfill.mq5` | 8,088 | 8,088 | Byte-identical (`f1e0b8948…`). Same treatment as DUP-P-01. |
| DUP-P-03 | `MT5_DELIVERY/QF_MT5_PreflightDataCapture.mq5` ⇄ `adapters/mt5/QF_MT5_PreflightDataCapture.mq5` | 6,466 | 6,466 | Byte-identical (`1d2c70687…`). Same treatment. |
| DUP-P-04 | `reports/V122_PARITY_20260812_1958.json` ⇄ `reports/V122_PARITY_20260812_2032.json` | 965 | 965 | Byte-identical (`4882241914…`); same content, same input CSV, same metrics. Two redundant re-runs. CP-C-016 proposes collapsing to one canonical (or naming with run semantics). |
| DUP-P-05 | `adapters/mt5/TRIPLE_demo_reconciliation_template.csv` ⇄ `adapters/mt5/V8_demo_reconciliation_template.csv` | 263 | 263 | Byte-identical (`df15adb38…`); identical CSV templates. CP-C-017 proposes one shared template. |
| DUP-P-06 | `adapters/mt5/TRIPLE_alert_parity_template.csv` ⇄ `adapters/mt5/V8_alert_parity_template.csv` | 136 | 136 | Byte-identical (`2ce7415ab…`); same as DUP-P-05. |

**Project-internal redundant bytes: ~24 KB (negligible).**

**CROSS-AREA (project `data/raw/` ⇄ `/home/user/uploads/` user area, byte-identical):**

| File | Size | Note |
|---|---|---|
| `data/raw/GOLD m5.txt` ⇄ `uploads/GOLD m5.txt` | 6,063,707 | 23.7 MB total redundant across 5 GOLD TXT files. `data/raw/` is project canonical; `uploads/` is the user's staging area. DO NOT delete from uploads/ without explicit user approval — uploads is user-controlled space. Recommendation: note the duplicate relationship in Capacity Preservation CP; consider replacing uploads copies with a manifest pointer (CP-C-013). |
| `data/raw/GOLD m1.txt` ⇄ `uploads/GOLD m1.txt` | 6,091,270 | |
| `data/raw/GOLD m15.txt` ⇄ `uploads/GOLD m15.txt` | 6,090,310 | |
| `data/raw/GOLD m30.txt` ⇄ `uploads/GOLD m30.txt` | 3,608,627 | |
| `data/raw/GOLD h1.txt` ⇄ `uploads/GOLD h1.txt` | 1,813,785 | |

Note: `uploads/QF_History_*_Rates.csv` are NOT duplicates of `data/raw/XAUUSD_o_*.csv`
(hashes all differ; distinct files). The `data/preflight/QF_Preflight_PERIOD_M5_Rates.csv`
is NOT a duplicate of either demo or real collected preflight CSV (three distinct
hashes, per CLM-018).

**NOT duplicates (falsely suspected, VERIFIED distinct):**
- `_console.json` files in `reports/indicator_audits/`: all 1-byte-off sisters with
  different content (console capture vs structured result); NOT redundant.
- `demo_preflight_Ticks.csv` vs `real_preflight_Ticks.csv`: different hashes
  (expected — different feeds).
- `adapters/pine/*.pine` vs `research/indicators/original/*.pine`: all different
  hashes (ported derivatives vs originals).
- `data/collected/QF_Triple_SR_V1_2_VirtualBackfill_{DEMO,REAL}_20260813.csv` vs
  `data/collected/longrun_20260814/*_LONGRUN.csv`: four distinct hashes
  (different date ranges).
- V122 parity JSONs other than 1958⇄2032 (four files) are all distinct (different
  inputs / different mq5_events counts / different max_pnl_diff values).

**Junk / dead-code candidates (UNVERIFIED, need deeper review before any action):**
- Zero `.bak`/`.orig`/`.old`/`~` backup files found.
- Zero `__pycache__/` directories found (good; excluded directories are clean).
- Zero zero-byte files found.
- `reports/experiment_11657492ca4e762e.json` and `reports/experiment_cfd3f912680b4f5c.json`:
  2.9 KB each, hash-uniqued, purpose unknown (appear to be experiment outputs).
  Marked UNVERIFIED_CANDIDATE; do not delete without B009 review.
- `research/cache/regime_filter_cache_BUGGY_LOOKAHEAD_20260812.json`: already
  G-106; active code does not load it (CLM-019). Retain for forensics per AP-015.
- `research/cache/exit_matrix_cache.json` (527 KB): reproducible from
  `research/indicators/exit_matrix_fast.py`; active code doesn't reference it
  by name (no `.py` file loads it directly in the grep). Marked RETAINED_WORKING;
  pruning candidate if CP-C-013 later verifies no consumer.
- `adapters/mt5/_deprecated/QF_Triple_SR_V1_3_0_RC1_DemoExecutor.mq5` (15.9 KB)
  + guide: explicitly in `_deprecated/`; retained for historical parity.
- `/home/user/uploads/` (106 MB, 354 files): outside project; user-controlled;
  not touched. Audit of this folder requires a separate batch with POL-01
  25-file chunks and explicit user consent.


---

## L. Rev-4 additions — SESS-2026-08-18-REHYDRATE (AUD-005)

Full detail: `PROJECT_OS/REHYDRATION_REPORT_20260818.md`. Inventory:
`PROJECT_OS/INVENTORY_20260818.csv` (559 rows, 100% metadata coverage).

### L.1 Operation Journal (append to §H)

| Op ID | Session | Action | Affected paths | Status | Output hash/state | Validation |
|---|---|---|---|---|---|---|
| OP-012 | SESS-2026-08-18-REHYDRATE | New-chat rehydration preflight: root/OS discovery, capacity, symlink/archive scan | `/home/user/` | COMPLETED | 1 root, 1 OS, no conflict, no archives/symlinks; 103.6 MB / 559 files | find/du/df |
| OP-013 | SESS-2026-08-18-REHYDRATE | Anchor hash re-verification (8 P0/P1 files) | POLICIES, DECISION_LOG, core x3, MT5_DELIVERY x3 | COMPLETED | 8/8 MATCH incl. L1 20,853 B and L3 19,310 B | sha256sum + stat |
| OP-014 | SESS-2026-08-18-REHYDRATE | Whole-workspace metadata inventory + sha256 duplicate sweep | `/home/user/quantforge`, `/home/user/uploads` | COMPLETED | 559 rows written to INVENTORY_20260818.csv; 25 dup groups / 6.32 MB | python read-only walk |
| OP-015 | SESS-2026-08-18-REHYDRATE | Batch B014 deep review: V1.2.3 delivery + compile/parity evidence | 13 files (see report §5) | COMPLETED | CLM-022..028 recorded | content read + decoded UTF-16 logs |
| OP-016 | SESS-2026-08-18-REHYDRATE | OS checkpoint (rehydration report, inventory, handoff banner, this section) | `PROJECT_OS/` only | COMPLETED | 4 OS files written/updated; zero non-OS files touched | post-write verification below |

**Non-mutation verification:** all 473 project files outside `PROJECT_OS/`
and all 86 upload files are byte-unchanged; no project code executed, no
dependency installed, no external/broker action taken.

### L.2 Evidence and Claim Ledger (append to §B)

| ID | Claim | Evidence | Status |
|---|---|---|---|
| CLM-022 | Rev3 active task "compile V1.2.2 L1+L3" is current | V1.2.3 stack dated 2026-08-16/17 exists project-wide | STALE |
| CLM-023 | Capacity = project 44 MB / uploads 106 MB / 385 files | measured 59 MB / 47 MB / 473 files | STALE |
| CLM-024 | DELIVERY_V1_2_3_STATUS BASE DD ~13.0%, WORST DD ~17.1% | GOLDEN_Summary.json: 19.41% / 24.81% | CONTRADICTED |
| CLM-025 | Quickstart "or the full range visible on your chart" is safe | golden tolerance `trades_max_delta: 0` | VERIFIED_DEFECT (P1) |
| CLM-026 | V1.2.3 ST SingleFile v1.233 compiles + runs clean | uploads/20260817.log, 0 errors, ex5 582,297 B, banner v=1.233 | VERIFIED |
| CLM-027 | V1.2.3 L1/L3 (v1.231) compile status | no evidence in any log | UNVERIFIED |
| CLM-028 | No V1.2.3 parameter drift | 42 tester inputs == frozen block | VERIFIED |
| CLM-029 | CU-0's 23.7 MB GOLD raw⇄uploads duplication | upload-side copies removed by OP-011; re-sweep finds none | RESOLVED/HISTORICAL |

### L.3 Batch and Coverage Register (append to §G)

| Batch ID | Purpose | Files | Status | Notes |
|---|---|---|---|---|
| B014 | V1.2.3 delivery + compile/parity evidence | 13 | CONTENT_REVIEWED_COMPLETE | This session. CLM-022..028. |
| B015 | V1.2.3 MQ5 line-by-line: L1 (36 KB), L3 (27 KB), ST, SingleFile, Conviction.mqh | 5 | NOT_CONTENT_REVIEWED | P0 next — live-safety surface |
| B016 | New core modules: conviction_filters, money_management, universal_framework, stress_test, percentile_report | 5 | NOT_CONTENT_REVIEWED | P1 — Python canonical for V1.2.3 |
| B017 | scripts/ + scripts/parity/ | 6 | NOT_CONTENT_REVIEWED | P1 — parity gate + audit tooling |
| B018 | reports/V123_* (10) + V123_FULL_STACK_30_90_AUDIT_20260816.md | 10 | NOT_CONTENT_REVIEWED | P1 — claims needing verification |
| B019 | reports/parity_golden/ profiling (16 files, 14 MB) | 16 | NOT_CONTENT_REVIEWED | P2 — schema/rowcount/provenance |
| B020 | research/srb/ + ARCHIVE_SRB_PRO_V1 | 34 | NOT_CONTENT_REVIEWED | P2 |
| B021 | core/ legacy 25 modules (was B002) | 25 | NOT_CONTENT_REVIEWED | P2 |
| B022 | uploads/ documentation corpus | 84 | NOT_CONTENT_REVIEWED | P2 — POL-01 chunking |
| B023 | reports/indicator_audits/ (153 JSON) + top-level reports | 200 | NOT_CONTENT_REVIEWED | P3 |
| B024 | data/ raw+collected profiling, adapters/, app.py, docs/, journal/, memory/ | ~100 | NOT_CONTENT_REVIEWED | P3 |

### L.4 Session Trace (append to §I)

| Session ID | Active task | OS rev | Agent/model | CONTEXT_SOURCE | Batches reviewed | Artifacts created | Decisions | Failures | Quality result | Next action |
|---|---|---|---|---|---|---|---|---|---|---|
| SESS-2026-08-18-REHYDRATE | New-chat rehydration + state reconciliation | 3 (read) | UNKNOWN_ARENA_ORCHESTRATOR | CURRENT_CONTEXT + USER_SUPPLIED_WORKSPACE | B000 re-verify, B014 | REHYDRATION_REPORT_20260818.md, INVENTORY_20260818.csv, handoff banner, §L | None (escalated to user) | None | SELF_ASSESSED: PASS_WITH_LIMITATIONS (OS found stale vs project; 514 files still NOT_CONTENT_REVIEWED) | User decision: canonical version / errata / parity-run permission |

### L.5 Audit Run Record (append to §K)

| Audit ID | Trigger / Type | Session | CONTEXT_SOURCE | Scope | Deltas | Findings | Proposals | Next action |
|---|---|---|---|---|---|---|---|---|
| AUD-005 | T1 rollover (new chat) + T5 material workspace delta | SESS-2026-08-18-REHYDRATE | CURRENT_CONTEXT | Phase 0-2 full + B014 | Project 385→473 files, 44→59 MB, entire V1.2.3 stack unrecorded by OS | CLM-022..029; compile gate PASSED for v1.233; parity gate BLOCKED + mis-specified window; DD figures understated in delivery doc | E-ERRATA-DOC-001 (quickstart date range), E-ERRATA-DOC-002 (DD table), CP-C-019 (OS rev4 to absorb V1.2.3 program) — all DRAFT, none filed | Await user decision (report §9) |

### L.6 Proposal candidates raised (not drafted, not approved)

| ID | Title | Class | Priority |
|---|---|---|---|
| E-ERRATA-DOC-001 | Fix `PARITY_TEST_QUICKSTART.md` Step 3 date range; remove "or the full range visible on your chart"; state trades must equal 997 | Expedited Errata (doc only) | P1 |
| E-ERRATA-DOC-002 | Correct BASE/WORST drawdown row in `DELIVERY_V1_2_3_STATUS.md` to golden values (19.41% / 24.81%) | Expedited Errata (doc only) | P1 |
| CP-C-019 | OS rev4: absorb the V1.2.3 Full Stack program into Charter/Map/registers; re-baseline objective and level ladder | Standard CP (OS-internal scope) | P0 governance |
| CP-C-020 | Align `compare_parity.py` DEFAULT_UPLOAD to `/home/user/uploads/parity_run` | Standard CP (source, 1 line) | P2 |

---

## M. External Research Register (EXT) — opened 2026-08-21

Governed by `06_EXTERNAL_RESEARCH_FILTER.md`. Adoption is recorded but is NOT
evidence. `CONFLICT=YES` means the source sells the solution it recommends.

| ID | Claim | Source class | Conflict | Grade | Applies to | Result on our data | Status |
|---|---|---|---|---|---|---|---|
| EXT-001 | ATR 2.0× stop is the best general-purpose stop | VENDOR + PRACTITIONER (multiple) | YES (3 of 5) | B | Indicator GAP-A (no/mispriced stop) | **TRAIN PF 0.957→1.307; HOLDOUT 1.181→1.471** | **TESTED_PASS** |
| EXT-002 | Chandelier Exit (HH22 − 3×ATR22) is the top performer (51.3% WR, +$0.81 expectancy, −10.2% DD across 595 symbols) | VENDOR | YES | B | Indicator GAP-A | **TRAIN PF 0.889, net −$733; HOLDOUT PF 1.015** | **TESTED_FAIL** |
| EXT-003 | MFE-percentile targets + trail at 50% median MFE lift capture 40%→65-75%, +30-60% net | JOURNAL_PLATFORM | YES | B | Indicator GAP-B (exit design) | **TRAIN PF 0.937, net −$632** | **TESTED_FAIL** |
| EXT-004 | Hybrid ATR with $ floor/cap prevents extreme stop values | PRACTITIONER (kjtradingsystems) | NO | B | Indicator GAP-A | **TRAIN PF 1.290 DD 40.5%; HOLDOUT PF 1.511 DD 27.1%** — best holdout, not selected (protocol) | **TESTED_PASS** |
| EXT-005 | ATR stops beat dollar stops only 66% of the time; the no-stop case often beats both | PRACTITIONER | NO | A | Methodology | Confirmed: no-stop arm beat 3 of 6 arms on holdout | **ACCEPTED_AS_METHOD** |
| EXT-006 | Winners' p90 MAE is the minimum defensible stop | PRACTITIONER (MQL5) | NO | B | V1.2.2 GAP-1 | **NOT_APPLICABLE** — winners' MAE is censored by the stop itself; rule is circular here | **NOT_APPLICABLE** |
| EXT-007 | Session/time-of-day filtering | FORUM / retail consensus | NO | C | V1.2.2 GAP-3 | Not tested — 21 trades in best bucket, overfit risk too high | PROPOSED |

**Dissent recorded:** EXT-001/002/003 are contradicted by EXT-005, which is the
only Grade-A source in the set and the only one with no commercial conflict.
EXT-005's caution proved correct: the two most-recommended methods (EXT-002,
EXT-003) both failed.

### M.1 Audit map addition

| Dom ID | Domain | Coverage | Next trigger | Priority |
|---|---|---|---|---|
| J-19 | External Research Currency (XRF) | ACTIVE — first sweep 2026-08-21 | T2 subject closure or T7; recheck ≤ quarterly | P3 |
