# QuantForge Workspace Rehydration and State-Reconciliation Report

_Session: SESS-2026-08-18-REHYDRATE. OS revision read: 3. Audit ID: AUD-005._
_Scope: read-only Phase 0–2 + first bounded deep batch (B014). OS-internal writes only._

---

## ROLLCALL

```text
ROLLCALL
SESSION:    SESS-2026-08-18-REHYDRATE
MODEL:      UNKNOWN_ARENA_ORCHESTRATOR
CONTEXT:    CURRENT_CONTEXT (live filesystem) + USER_SUPPLIED_WORKSPACE
TRIGGER:    T1 (context rollover, new chat) + T5 (material workspace delta detected)
OS_REV:     3
ACTIVE_WRITER: NONE (released by SESS-2026-08-15-CU0) -> proceed authorized
IN_PROGRESS OPS: [] (OP-001..OP-011 all COMPLETED)
ONE BOUNDED NEXT ACTION: see §9 — BLOCKED ON USER DECISION (canonical-version conflict)
SUBSYSTEM CHECK: 2 (OS read) -> 3 (T1/T5 audit) -> 1 (NOT ENTERED; zero project mutations)
```

**Provenance note (important).** The workspace was rehydrated into this session
from a git checkout. **Every file mtime is identical (2026-08-17)**, so
modification time carries ZERO evidential value in this session. All recency
and delta claims below are derived from content, filename date stamps, hashes,
and internal document dates only.

---

## 1. Discovered roots and Project OS

| Item | Result |
|---|---|
| Candidate QuantForge roots | **1** — `/home/user/quantforge` |
| Candidate Project OS locations | **1** — `/home/user/quantforge/PROJECT_OS/` (`OS/` does not exist) |
| Project OS conflict | **NONE** |
| Structure preserved | YES (not flattened) |
| Archives / symlinks | NONE |
| Duplicate project copies | NONE inside `/home/user` |
| Upload area | `/home/user/uploads/` (86 files, flat, user staging) |

## 2. Capacity preflight

| Metric | Value |
|---|---|
| Capacity state | `ABSOLUTE_SIZE_ONLY` (no Arena storage meter exposed; denominator UNKNOWN — not invented) |
| `/home/user/quantforge/` | 59 MB, 473 files |
| `/home/user/uploads/` | 47 MB, 86 files |
| Combined | 103.6 MB, 559 files |
| Filesystem | 25 GB total, 4.2 GB used, 20 GB available (18%) |
| `PROJECT_OS/` | ~236 KB before this session (1 MiB hard ceiling, 700 KB compaction trigger) |
| Threshold fired | NO. No 90% rule active. No cleanup performed. |

Handoff rev3 capacity figures (project 44 MB, uploads 106 MB) are **STALE** — see CLM-023.

## 3. Anchor hash verification (P0/P1 integrity gate) — ALL PASS

| File | Expected (OS) | Observed | Size | Verdict |
|---|---|---|---|---|
| `POLICIES.md` | `3ce6bde4083c…` | `3ce6bde4083c…` | 3,403 | MATCH |
| `memory/DECISION_LOG.jsonl` | `fa5afdb3be09…` | `fa5afdb3be09…` | 31,063 | MATCH |
| `core/triple_v1_2.py` | `df200e401a60…` | `df200e401a60…` | 3,480 | MATCH |
| `core/stability.py` | `38bd69305719…` | `38bd69305719…` | 10,264 | MATCH |
| `core/rabbit_hole_guard.py` | `624952db0dcd…` | `624952db0dcd…` | 6,684 | MATCH |
| `MT5_DELIVERY/…V1_2_2_Level1_DemoTrading.mq5` | `0d1351c8a476…` | `0d1351c8a476…` | 20,853 | MATCH |
| `MT5_DELIVERY/…V1_2_2_Level3_RealReadOnly.mq5` | `3e8627cb7ac6…` | `3e8627cb7ac6…` | 19,310 | MATCH |
| `MT5_DELIVERY/…V1_2_2_VirtualBackfill_LONGRUN.mq5` | `636cb587490a…` | `636cb587490a…` | 9,065 | MATCH |

The V1.2.2 compile targets named in the rev3 Handoff are byte-intact. Hash
identity proves non-modification only — it does **not** prove compile or parity.

## 4. MATERIAL DELTA — the Project OS is behind the project (P0 governance)

The OS was last written on **2026-08-15** (rev3). The project tree contains a
substantial, internally-dated **2026-08-16 / 2026-08-17 V1.2.3 "Full Stack"
program** that no OS register, batch, decision, proposal, or audit record
mentions. Project file count grew **385 → 473** and size **44 MB → 59 MB**
relative to the OS's own B000 inventory.

New, OS-unrecorded subsystems (evidence: paths + file contents):

| Area | Unrecorded artifacts |
|---|---|
| MT5 delivery | `QF_V1_2_3_Conviction.mqh`, `QF_Triple_SR_V1_2_3_Level1_DemoTrading.mq5` (36,227 B, v1.231), `…_Level3_RealReadOnly.mq5` (26,915 B, v1.231), `…_StrategyTester.mq5` (22,677 B, v1.232), `QF_V123_ST_SingleFile.mq5` (25,780 B, v1.233), `DELIVERY_V1_2_3_STATUS.md`, `PARITY_TEST_QUICKSTART.md`, rewritten `README_INSTALL.txt` |
| Core | `conviction_filters.py`, `money_management.py`, `universal_framework.py`, `stress_test.py`, `percentile_report.py` (core 25 → 30 files) |
| Scripts | `scripts/parity/gen_parity_golden.py`, `scripts/parity/compare_parity.py`, `run_ablation.py`, `run_project_audit.py`, `run_v123_audit.py`, `build_component_journal.py` |
| Reports | `reports/parity_golden/{BASE,BEST,MID,WORST}/` (16 files, 14 MB golden reference set), 10 `V123_*` reports/CSVs incl. `V123_FULL_STACK_30_90_AUDIT_20260816.md`, `V123_PROJECT_AUDIT_FINAL.md` |
| Research | `research/srb/` (19 files) + `research/srb/ARCHIVE_SRB_PRO_V1/` (15 files), 11 `v123_*.py` studies |
| Uploads | `20260817.log` (766,982 B, UTF-16LE MetaTester log) |

**Classification:** the rev3 Live Handoff's "active bounded task = compile
V1.2.2 L1+L3" is `STALE`. It is not contradicted as history — it is simply
superseded by work the OS never captured. Per §9 of the continuation prompt
this changes the next action, so it is escalated to the user rather than
resolved unilaterally.

## 5. FIRST DEEP BATCH — B014: V1.2.3 delivery + compile/parity evidence

Files content-reviewed this batch (13):
`MT5_DELIVERY/DELIVERY_V1_2_3_STATUS.md`, `MT5_DELIVERY/PARITY_TEST_QUICKSTART.md`,
the four V1.2.3 MQ5/MQH headers (property/version/order-call grep),
`reports/parity_golden/{BASE,WORST}/GOLDEN_Summary.json`,
`scripts/parity/compare_parity.py` (structure/paths/deps),
`uploads/20260817.log` (full, decoded), `uploads/20260814.log` (full, decoded),
plus OS `00_`,`01_`,`02_`,`03_` (governance re-read).

### 5.1 VERIFIED: the D-010 compile gate has been passed — for one EA

`uploads/20260817.log` is a genuine MetaTester 5 build 6090 log, 2,949 lines,
14:38:58 → 20:19:21 on 2026-08-17. It proves:

- A compiled artifact `Experts\ 1.2-3 tester.ex5` (582,297 bytes) **loaded and
  ran** — therefore MetaEditor compiled it successfully. **Zero** error /
  warning / "cannot open" lines in the entire log.
- Banner: `QF_V123_ST INIT symbol=XAUUSD_o tf=M5 scenario=BASE orders=NONE v=1.233`.
  `v=1.233` uniquely identifies **`QF_V123_ST_SingleFile.mq5`** (the only
  workspace file with `#property version "1.233"`).
- Run completed: `Test passed in 5:40:22.951`, 1,003,443,47 ticks / 1,105,67 bars
  generated, `DEINIT reason=1`, `Wrote QF_V123_ST_BASE/Summary.txt`.
- All 42 frozen V1.2.3 inputs echoed by the tester match the frozen parameter
  block in `DELIVERY_V1_2_3_STATUS.md` exactly (TiaLength=52, FastHT=2,
  SlowHT=4, Stop/Activation=16.0, RunnerLock=1.0, Trail 5/3.0/4.0, MaxHold=72,
  BaseRisk=0.016, TierA=2.0, **TierB=0.0**, TierC=1.0, Period=90, WD=0.75/0.25,
  CircuitBrake=0.8, spread=0.35, slip=0.03, comm=10.0, swaps −89.136/+3.45,
  ServerUtcOffset=3, HMA=360/shift 2, Ravand 18/60). **No parameter drift.**
- `orders=NONE` confirmed at runtime; static grep of L3 + both ST EAs finds
  order-mutation tokens **only** inside comments and one `Print()` string.

Observed BASE result:
`trades=1077 wins=548 losses=529 WR=50.88% PF=1.334 Net=$8,559.21 WD=$6,934.14 Final=$2,625.07 DD=$1,253.00 (S=977 T=3 R=52 E=45 P=0) CB=ok`

### 5.2 VERIFIED DEFECT (P1) — the parity gate as documented is guaranteed to FAIL

`GOLDEN_Summary.json` (BASE) is pinned to **100,022 bars, 2025.01.22 13:35 →
2026.06.23 04:10, 997 trades**, with tolerance **`trades_max_delta: 0`**.
The executed run covered **2025.01.22 → 2026.08.14** and produced **1,077
trades**. A +80-trade delta against a zero-tolerance trade count is an
automatic FAIL that says nothing about signal parity.

Root cause is in the instructions, not the engine: `PARITY_TEST_QUICKSTART.md`
Step 3 says *"Date range: 2025-01-22 → 2026-06-23 **(or the full range visible
on your chart)**"*. That parenthetical is incompatible with
`trades_max_delta: 0`. Status: `VERIFIED_DEFECT` / `FIX` / P1.
Disposition: documentation errata (E-ERRATA class) — **not filed**, awaiting
the §9 decision. No file edited.

### 5.3 CONTRADICTED — stale expected-value table in the delivery doc

| Claim | `DELIVERY_V1_2_3_STATUS.md` | `GOLDEN_Summary.json` (authoritative artifact) | Verdict |
|---|---|---|---|
| BASE Net after WD | ~$22,400 | $23,154.89 | PARTIAL (3.4% low, inside 5% tol) |
| BASE max DD | ~13.0% | **19.41%** | `CONTRADICTED` (6.4pp; tol is 2.0pp) |
| WORST Net after WD | ~$13,900 | $13,936.21 | VERIFIED |
| WORST max DD | ~17.1% | **24.81%** | `CONTRADICTED` (7.7pp) |

Per the source-of-truth matrix, the generated golden artifact outranks the
narrative delivery note. The **drawdown figures a user would rely on to decide
"is this acceptable risk" are understated by 6–8 percentage points** in the
delivery doc. P1 for user-facing risk communication; P2 technically (the
engine's own golden set is correct).

### 5.4 Additional findings

- **P2 path ambiguity:** `compare_parity.py` resolves `DEFAULT_UPLOAD` to
  `<quantforge>/uploads/parity_run`, i.e. `/home/user/quantforge/uploads/…`,
  but the real staging area is `/home/user/uploads/`. `--run-dir` overrides it,
  so this is an inconvenience, not a blocker. `UNVERIFIED_CANDIDATE` → errata.
- **P2 version spread:** L1/L3 are `1.231`, ST is `1.232`, ST-SingleFile is
  `1.233`, while `DELIVERY_V1_2_3_STATUS.md` declares "Parity version: 1.231".
  The *only* build with runtime evidence is 1.233. L1 (1.231) and L3 (1.231)
  compile status remains **UNVERIFIED**.
- **BLOCKED:** the parity gate cannot run — `uploads/parity_run/` does not
  exist and no `Ledger.csv` / `Summary.txt` from the 2026-08-17 run was ever
  copied back. Only the MetaTester log came back. The tester wrote them to
  `<MT5>/Tester/files/QF_V123_ST_BASE/` on the user's Windows machine.
- **`uploads/20260814.log`** is the older V1.2.2 tester run
  (`QF_TESTER SUMMARY trades=1094 WR=50.91% PF=1.451 PnL=3670.80 DD=188.98`),
  clean, no errors — consistent with the V1.2.2 record. Reviewed, no conflict.

## 6. Capacity / duplicate re-sweep (whole workspace, sha256)

25 byte-identical duplicate groups, **6.32 MB** redundant total.

- The 23.7 MB `data/raw/GOLD *.txt` ⇄ `uploads/` duplication recorded at CU-0
  is **GONE** — OP-011 removed the upload-side copies. CU-0's capacity finding
  is now historical.
- Largest remaining: `QF_Preflight_Ticks.csv` 5.86 MB (project ⇄ uploads).
- 9 pine/txt pairs (`research/indicators/original/*.pine` ⇄ `uploads/*.txt`)
  and 3 SRB archive text pairs — these are original-source ⇄ upload pairs.
- DUP-P-01/02/03 (MT5_DELIVERY ⇄ adapters/mt5) still present, ~24 KB, retained
  deliberately per CP-C-010.
- Zero-byte files: none. Backup/`__pycache__` litter: none.

**No deletion, move, or archive performed or proposed for execution.**

## 7. Coverage after this session

| Bucket | Files |
|---|---|
| Metadata inventory (`INVENTORY_20260818.csv`) | **559 / 559 = 100%** |
| `CONTENT_REVIEWED_COMPLETE` | 13 (batch B014) + 4 OS docs re-read |
| `CONTENT_REVIEWED_PARTIAL` | ~28 (B001/B003/B005 legacy partials) |
| `NOT_CONTENT_REVIEWED` | ~514 |
| `BLOCKED_UNOPENABLE` | 0 |
| `PROTECTED_SENSITIVE_NOT_OPENED` | 0 (no credential material observed) |

Campaign batches queued (see `02_REGISTERS.md` §G for B015–B024).

## 8. Contradiction ledger added this session

| ID | Claim | Status |
|---|---|---|
| CLM-022 | Handoff rev3: "active task = compile V1.2.2 L1+L3" | `STALE` — superseded by the V1.2.3 stack |
| CLM-023 | Handoff rev3 capacity: project 44 MB / uploads 106 MB / 385 files | `STALE` — now 59 MB / 47 MB / 473 files |
| CLM-024 | `DELIVERY_V1_2_3_STATUS.md` BASE DD ~13.0%, WORST DD ~17.1% | `CONTRADICTED` by golden (19.41% / 24.81%) |
| CLM-025 | `PARITY_TEST_QUICKSTART.md` "or the full range visible on your chart" | `VERIFIED_DEFECT` vs `trades_max_delta: 0` |
| CLM-026 | V1.2.3 ST SingleFile v1.233 compiles and runs clean on MT5 | `VERIFIED` (20260817.log, zero errors) |
| CLM-027 | V1.2.3 L1 (1.231) and L3 (1.231) compile status | `UNVERIFIED` — no evidence either way |
| CLM-028 | 42 runtime inputs match the frozen V1.2.3 parameter block | `VERIFIED` — no parameter drift |

## 9. ONE NEXT ACTION — blocked on user decision

```text
NEXT_ACTION:
  Resolve the canonical-version conflict, then re-run the BASE Strategy-Tester
  parity gate on the EXACT golden window (2025.01.22 -> 2026.06.23) and return
  Ledger.csv + Summary.txt so compare_parity.py can be run.

WHY NOW:
  The Project OS still points at a V1.2.2 compile that the project has moved
  past. The V1.2.3 EA already compiled and ran clean (CLM-026), but its single
  run used a longer date window than the frozen golden set, so the parity gate
  cannot be evaluated (CLM-025) and no ledger was returned. Parity PASS is the
  documented precondition for ANY chart attachment.

RELEVANT PATHS / EVIDENCE:
  quantforge/MT5_DELIVERY/QF_V123_ST_SingleFile.mq5   (v1.233, sha 0035c47fa1d8b2c6)
  quantforge/reports/parity_golden/BASE/GOLDEN_Summary.json
  quantforge/scripts/parity/compare_parity.py
  uploads/20260817.log
  PROJECT_OS/01_LIVE_HANDOFF.md (rev3, stale task)

ALLOWED ACTIONS (this agent, without further approval):
  Read-only study; OS-internal register/handoff updates; continue the
  content-review campaign (B015+).

VALIDATION:
  compare_parity.py --scenario BASE ends with "RESULT: PASS".
  Pre-check: MT5 Summary.txt trades == 997 exactly (trades_max_delta = 0).

STOP_IF:
  Any compile error; trades != 997 on the corrected window; RESULT: FAIL;
  any banner showing account=REAL with orders enabled.

APPROVAL_REQUIRED:
  YES — three separate items, none assumed:
   (a) Which version is canonical: V1.2.2 shadow (OS rev3) or V1.2.3 full stack?
   (b) Permission to file the two documentation errata (CLM-024, CLM-025) as
       E-ERRATA proposals — no source/logic file is touched by either.
   (c) Permission to EXECUTE compare_parity.py (project code execution +
       pandas dependency) once the run artifacts arrive.
```

## 10. Mutation statement

**No existing project file was created, modified, moved, renamed, deleted, or
executed in this session.** No project code was run or imported. No
dependencies were installed. No broker, credential, chart, or trading action
occurred. Writes were confined to `PROJECT_OS/`:
`REHYDRATION_REPORT_20260818.md` (new), `INVENTORY_20260818.csv` (new),
`01_LIVE_HANDOFF.md` (updated), `02_REGISTERS.md` (appended) — all
pre-authorized OS-internal maintenance under Charter §A / approval class 3.
