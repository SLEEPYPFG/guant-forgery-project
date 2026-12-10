# QuantForge Live Handoff
_OS revision: 3 (ONE-MACHINE integration, 2026-08-15)._
_Session: SESS-2026-08-18-REHYDRATE — active writer released._

> ## ⚠ READ FIRST — REV3 TASK BLOCK BELOW IS STALE (2026-08-18)
>
> A new-chat rehydration (AUD-005, `REHYDRATION_REPORT_20260818.md`) verified
> that the project advanced to a **V1.2.3 Full Stack** program on 2026-08-16/17
> that this OS never recorded. Everything below the "Session state" heading
> describes the **V1.2.2 compile task, which is superseded**.
>
> **Do not action the V1.2.2 compile block until the user answers the
> canonical-version question in §9 of the rehydration report.**
>
> Verified this session (read-only, zero project mutations):
> - All 8 V1.2.2 anchor hashes still MATCH — nothing was tampered with.
> - `QF_V123_ST_SingleFile.mq5` v1.233 **compiled and ran clean** in MetaTester
>   on 2026-08-17 (`uploads/20260817.log`, 0 errors) → D-010 compile gate PASSED
>   for that EA. V1.2.3 L1/L3 (v1.231) compile status remains UNVERIFIED.
> - All 42 runtime inputs match the frozen V1.2.3 parameter block — no drift.
> - The BASE parity gate **cannot be evaluated**: the run used
>   2025.01.22→2026.08.14 (1,077 trades) against a golden set frozen at
>   2025.01.22→2026.06.23 (997 trades) with `trades_max_delta: 0`; and no
>   `Ledger.csv`/`Summary.txt` was ever returned to `uploads/`.
> - `DELIVERY_V1_2_3_STATUS.md` understates drawdown (BASE 13.0% vs golden
>   19.41%; WORST 17.1% vs golden 24.81%) — CLM-024.
>
> **UPDATE 2026-08-18 (later):** user confirmed the objective — V1.2.3 Full
> Stack must behave identically on MT5 as in Python. Python is canonical by
> definition. Five parity defects found and fixed (CP-C-021, CP-C-022):
> lot flooring, LP-004 same-bar block, Python's unphysical continuous lots,
> HMA sq 19-vs-18, ravand bucket alignment. Quantized golden generated at
> `reports/parity_golden_q/`. Frozen golden verified untouched.
>
> **One next action:** user recompiles the five v1.235 delivery files in
> MetaEditor, then runs the BASE tester on **2025-01-22 → 2026-06-23 exactly**
> and returns Ledger.csv + **Equity.csv** + Periods.csv + Summary.txt.
> **Blocked on that evidence:** the ~1-bar stop-exit lag (defect #6) cannot be
> diagnosed without the EA's per-bar Equity.csv.
> Full detail: `PROJECT_OS/PARITY_FINDINGS_20260818.md` Addendum 6.

## Permanent ROLLCALL template (required at session start)

Every future session MUST produce a rollcall before any project action:

```text
ROLLCALL
SESSION:    <new-session-id>
MODEL:      UNKNOWN_ARENA_ORCHESTRATOR
CONTEXT:    CURRENT_CONTEXT | PLATFORM_CONTINUATION_SUMMARY | USER_SUPPLIED_SUMMARY | PROJECT_OS_ONLY | UNKNOWN
TRIGGER:    T1 | T2 | T3 | T4 | T5 | T6 | T7 (identify which fired)
OS_REV:     3 (or latest read from 00_ header)
ACTIVE_WRITER: NONE (must be NONE to proceed; otherwise resolve stale op)
IN_PROGRESS OPS: [] (list any OP-* with status IN_PROGRESS; resolve before new work)
ONE BOUNDED NEXT ACTION: compile L1+L3 (per EXACT block below)
VALIDATION: 0 MetaEditor errors per file; sha256 + size match before compile
STOP_IF: any compile error; sha/size mismatch; wrong file from adapters/
APPROVAL REQ'D: chart attach requires next-turn approval; AllowTrading requires separate opt-in
SUBSYSTEM CHECK: 2 (OS read) → 3 (Updater trigger audit) → 1 (Project compile ONLY)
```

If the ROLLCALL shows a stale active writer, an `IN_PROGRESS` op, an OS
revision higher than the one read, or conflicting hashes, the session must
STOP, inspect, and produce a reconciliation report before touching project
files.

---

## Session state
- Last updated: 2026-08-15 01:20 UTC (canonical). User display tz Asia/Tehran.
- Active writer: **NONE RELEASED.**
- Last consistent checkpoint: M0b rev1 governance applied + CU-0 baseline
  continuous-upgrade audit complete (rotating audit map initialized,
  duplicate hash-sweep complete, CU protocol integrated).
- Project phase: **Phase 5 / Level 0 → Level 1+3 handoff (pre-compile).**
- Compilation is the next validation action ONLY (per D-010). Compile success
  does NOT authorize chart attachment, AllowTrading=true, or any live-side
  action — those are separate gated steps with their own STOP_IF and
  explicit approvals.

## Context rollover reconciliation (CU-0)
- MODEL_IDENTITY: UNKNOWN_ARENA_ORCHESTRATOR.
- CONTEXT_SOURCE: USER_SUPPLIED_SUMMARY (continuous-upgrade prompt) +
  CURRENT_CONTEXT (live filesystem verification).
- Both OS locations inspected: `PROJECT_OS/` exists and was at rev1 (160 KB)
  when this session started; `OS/` does not exist. No conflict.
- M0/M0b were already complete. Continuation summary's state claims were
  verified against live hashes; all matched.
- Key hashes (P0/P1 anchors, unchanged across M0/M0b/CU-0):
  - `POLICIES.md` → `3ce6bde4083c…`
  - `memory/DECISION_LOG.jsonl` → `fa5afdb3be09…`
  - `core/triple_v1_2.py` → `df200e401a60…`
  - `core/stability.py` → `38bd69305719…`
  - `core/rabbit_hole_guard.py` → `624952db0dcd…`
  - `MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5` → `0d1351c8a476…`
  - `MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level3_RealReadOnly.mq5` → `3e8627cb7ac6…`
  - `MT5_DELIVERY/QF_Triple_SR_V1_2_2_VirtualBackfill_LONGRUN.mq5` → `636cb587490a…`
- No non-OS file was modified in M0, M0b, or CU-0 (verification: find-newer
  across project = 0 files).

## Active main objective
Four-week shadow observation of frozen Triple SR V1.2.2 via L1 (demo,
AllowTrading=false default, explicit opt-in required for any trading) and
L3 (real read-only overseer, zero trade-mutation calls). Before attachment,
the L1/L3 EAs must compile cleanly and the user must report success.

## Active bounded task (NEXT_ACTION) — COMPILE ONLY

```
NEXT_ACTION (user, COMPILE ONLY — DO NOT ATTACH YET):

  1. In MetaEditor (LiteFinance MT5), open EXACTLY these two files from the
     MT5_DELIVERY folder of the project (NOT from adapters/mt5/ — those are
     legacy/parallel copies and are not canonical):

       (a) <project>/MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level1_DemoTrading.mq5
           sha256   : 0d1351c8a4762365fddccae2ecf2d649f8c8f92a52d8d17b533ab4f46e18d8a0
           size     : 20,853 bytes
           version  : #property version "1.226"
           safety   : InpAllowTrading=false default; 50pt spread cap; 0.01
                      lot hard cap; FoK; $0.03 slip; kill switch; one
                      position; magic 260814

       (b) <project>/MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level3_RealReadOnly.mq5
           sha256   : 3e8627cb7ac65fe5fe344ad654a8ca9611b776283c9b0cf0af8eb1b6e23a1848
           size     : 19,310 bytes
           version  : #property version "1.226"
           safety   : grep-audited ZERO OrderSend/PositionOpen/PositionClose/
                      OrderModify/OrderDelete/CTrade/OrderClose/OrderCheck
                      (matches appear only in comments/Print strings)

  2. Press F7 (Compile) on each, one at a time.

  3. Verify: "0 errors, 0 warnings" (or warnings only that look benign — copy
     them verbatim if you are unsure).

VALIDATION (compile step only):
  - MetaEditor "Errors: 0" for both files.
  - File size and sha256 of each file you open match the values above
    BEFORE compiling (if not, STOP — the file was altered).

STOP_IF:
  - Any compile error: copy the EXACT error text (file + line + message)
    back to the agent. DO NOT hand-edit the file — the agent will file an
    E-ERRATA-L1-x or E-ERRATA-L3-x Expedited Errata Proposal.
  - File size or sha256 differs: STOP and report (possible accidental edit
    or wrong file opened from adapters/mt5/).
  - MetaEditor shows a version string other than "1.226".
  - You find yourself looking at a file under adapters/mt5/ — close it and
    open the MT5_DELIVERY/ copy; adapters/mt5/ is a legacy/parallel tree
    (see CP-C-010).

WHAT COMPILE SUCCESS DOES *NOT* DO (D-010, reinforced):
  - Does NOT authorize attaching the EA to any chart.
  - Does NOT authorize setting InpAllowTrading=true.
  - Does NOT prove signal parity, behavioral safety, or correct
    kill-switch / spread-cap / re-attach behavior (those require demo
    attach in a future bounded step, with separate validation and
    explicit approval).
  - Does NOT authorize any change to V1.2.2 parameters.

AFTER YOU REPORT COMPILE SUCCESS (next turn, not now):
  - Agent will present a separate explicit ATTACH proposal for L1 (DEMO
    chart, AllowTrading=false for banner/log verification first) and L3
    (REAL chart, read-only), including banner checks and independent
    STOP_IF conditions.
  - Trading-enable (InpAllowTrading=true on L1) is a separate third gate
    after attach produces clean banners + first ledger entries.

APPROVAL REQUIRED BEFORE ANY NON-COMPILE ACTION:
  - Chart attachment (next CP after compile).
  - Setting L1 InpAllowTrading=true (separate approval, after banners
    verified and user sees the QF_LEVEL1_INIT log line showing mode=TRADING_DEMO,
    orders=TRADES_DISABLED on the first attach).
  - Any non-OS file change (CP or E-ERRATA).
  - Any file move/archive/delete (CP-C-013 and others).
```

## Verified findings at rev2 end
- All rev1 findings retained (CLM-001..020).
- CU-0 added:
  - DUP-P-01..06: 6 project-internal byte-duplicate groups (24 KB total
    redundant) — three are MT5_DELIVERY ⇄ adapters/mt5/ parallel copies,
    one is a duplicate V122 parity JSON, two are identical CSV templates.
  - 23.7 MB of byte-identical GOLD raw TXT files exist between `data/raw/`
    (canonical) and `/home/user/uploads/` (user area) — recorded, NOT
    proposed for deletion without explicit user approval.
  - 18-domain rotating audit map initialized (02_REGISTERS §J).
  - Continuous Upgrade Protocol integrated into 05_ §I (T1–T7 triggers,
    audit loop, output format, change classes, priorities).
  - Session trace CONTEXT_SOURCE column populated for all sessions.
  - NO project files modified. NO code executed. NO dependencies installed.

## Risks and blockers (updated)
- **P0/P1 safety**: L1 must only attach to DEMO; user must visually confirm
  Navigator account label. L3 is grep-clean but runtime safety (file
  writes, objects, comment updates) is verified on-attach, not by grep.
- **P1 wrong-file risk (elevated by CU-0)**: `adapters/mt5/` contains 42
  legacy MQ5 files including byte-identical copies of the three MT5_DELIVERY
  files (DUP-P-01/02/03). The SHA256 values in the NEXT_ACTION block are the
  canonical reference — verify before compile. CP-C-010 will add lineage
  markers; not done in this session (no non-OS edits).
- **P1 capacity preservation risk**: project root 44 MB + uploads 106 MB
  = 150 MB absolute; denominator UNKNOWN; no threshold fires, but
  CP-C-013 Capacity Preservation Proposal is now PRIORITY with concrete
  duplicate evidence.
- **P2 L3 swap accrual (G-104)**: deferred to CP; affects multi-day virtual
  PnL precision, not signals.
- **P2 StrategyTester bugs (G-101)**: deferred.
- **P2 real MultiTF provenance (G-105)**: `data/raw/XAUUSD_o_*.csv` are
  distinct from `uploads/QF_History_*_Rates.csv` (different hashes);
  demo/real origin to be audited in B006.
- **P2 trial archaeology (CP-C-014)**: blocks DSR/PBO / new optimization;
  does NOT block compile or shadow.
- **Regime rotation hypothesis (Jul/Aug cooling)**: unmodified; shadow is
  the test. No retuning.

## Files a new session must read first (in order)
1. `PROJECT_OS/01_LIVE_HANDOFF.md` (this file) — STOP here if active writer
   is not released or an IN_PROGRESS operation exists.
2. `PROJECT_OS/00_CHARTER_AND_PROJECT_MAP.md` (charter, D-001..D-010,
   source-of-truth matrix).
3. `PROJECT_OS/02_REGISTERS.md` §H (Operation Journal — confirm no IN_PROGRESS),
   §I (Session Trace), §J (Audit Map), §K (Audit Run Record).
4. `PROJECT_OS/03_PROPOSALS_AND_RABBIT_HOLES.md` (CP queue — NONE approved).
5. `PROJECT_OS/05_QUALITY_AND_SESSION_PROTOCOL.md` §I (Continuous Upgrade
   Protocol) if arriving on a context rollover.
6. `MT5_DELIVERY/README_INSTALL.txt` (locked params + install steps) before
   any MT5 action.
7. `reports/LEVEL0_PARITY_REPORT_20260814.md` (parity baseline) before any
   research or tuning discussion.

## Files NOT to read on a short continuation
- `REASONING_HANDOFF.md` (71 KB narrative history; defer unless deep
  forensics needed — it will be compacted via CP-C-002).
- `/home/user/uploads/` 106 MB batch (POL-01 25-file chunk rule applies).
- `reports/indicator_audits/` 153 JSONs (defer to B010 deep batch).

## Workspace capacity status
- `/home/user/quantforge/`: 44 MB ABSOLUTE_SIZE_ONLY, PRESERVATION_RISK (D-003).
- `/home/user/uploads/`: 106 MB ABSOLUTE_SIZE_ONLY.
- `PROJECT_OS/`: see size below; well under 1 MiB soft budget.
- New large outputs are forbidden until CP-C-013 lands; avoid duplicate
  raw CSV copies; do not regenerate unchanged reports.

## Remaining review coverage
- B000 INVENTORIED, B001 PARTIALLY_REVIEWED (hash-pinned; line-byline pending
  B002), B003 PARTIALLY_REVIEWED, B005 PARTIALLY_REVIEWED.
- B002 core/ (25 py, 161 KB) — next research priority post-compile.
- B004 longrun CSVs schema/column audit — P2.
- B006 raw data (10 files, ~31 MB) — includes provenance audit for
  XAUUSD_o_*.csv (G-105).
- B007 adapters/ legacy lineage — CP-C-010 will address without moves/deletes.
- B008 research/ (minus lab) — 65 files, INVENTORIED_ONLY.
- B009 top-level reports (35 files) — INVENTORIED_ONLY.
- B010 indicator_audits/ (153 JSONs) — INVENTORIED_ONLY.
- B011 uploads/ (user area, 106 MB) — requires POL-01 chunked consent.
- B012 app.py dashboard (22 KB) — NOT_INVENTORIED; deferred to M1.
