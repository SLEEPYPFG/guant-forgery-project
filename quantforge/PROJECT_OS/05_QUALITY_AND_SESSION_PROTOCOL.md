# QuantForge Project OS — Quality and Session Protocol
_OS revision: 2 (CU-0 baseline audit, 2026-08-15). Revision 0 initial M0 build;
revision 1 governance update (D-001..D-010); revision 2 integrates the
Continuous Upgrade Protocol and adds the rotating Whole-Machine Audit Map.
Revision 2 is OS-internal only; no non-OS files modified._

This file defines the model-neutral workflow, writing standards, session
quality review, maturity roadmap, and checklists for all future Project OS
sessions.

---

## A. Model-Neutral Workflow (permanent 3-subsystem loop, rev3+)

Every future session operates three permanently-active subsystems
(see 00_ Charter §A "The Three Permanent Subsystems"):

1. **Subsystem 2 boot:** read the OS (Charter → Handoff → Op Journal → Build
   Report → proposals → incidents → batches). Produce the ROLLCALL block
   (session, model=UNKNOWN_ARENA_ORCHESTRATOR, context source, trigger, OS
   revision, active writer, IN_PROGRESS ops, one bounded next action,
   subsystem check).
2. **Subsystem 3 (Dynamic Continuous Updater) trigger check:** identify which
   T1–T7 trigger(s) fired. Run the minimum required audit per §I:
   - T1 (rollover): run Rollover Reconciliation + Delta Audit.
   - T2 (closure): run Subject-Closure Audit on the affected cone.
   - T3 (approved implementation completed/failed): run Post-Change Validation.
   - T4 (incident): run Incident-Driven Audit.
   - T5 (material data/capacity change): run Data/Capacity Delta Audit.
   - T6 (maturity promotion): run Promotion Readiness Audit.
   - T7 (explicit AUDIT command): run the specified scope.
   - If no trigger fires and no bounded task is active, record
     NO_MATERIAL_DELTA and take NO_ACTIONABLE_CHANGE_FOUND.
3. **Subsystem 2 (OS) update:** after any audit or project action, update
   registers, evidence, findings, CPs, handoff, and checkpoint.
4. **Subsystem 1 (Project) action:** only if a CP is approved (or an E-ERRATA
   is approved, or routine OS maintenance is pre-authorized) — execute the
   exact approved scope. Validate.
5. **Subsystem 2 + 3 close:** record the audit run in 02_ §K, update the
   rotating audit map (02_ §J), release active writer, state ONE bounded
   next action in 01_LIVE_HANDOFF.md.

The legacy 12-stage workflow below still applies INSIDE step 4 (project action)
and for OS maintenance; it is now wrapped by the trigger/audit loop. Deviation
is allowed only if the active bounded task explicitly covers one stage (e.g.,
a read-only reconnaissance session may stop with a handoff).

### Stage 1 — Preflight
- **Required inputs:** Arena workspace, user message, PROJECT_OS present.
- **Allowed:** read-only enumeration, metadata inspection, reading OS files.
- **Prohibited:** running project code, modifying files outside OS.
- **Output:** confirmed project root, confirmed OS location, active-writer
  check, any existing `IN_PROGRESS` operation inspection.
- **Quality check:** session ID assigned; timestamp recorded; no
  conflicting writer.

### Stage 2 — Main Objective Check
- **Required inputs:** `01_LIVE_HANDOFF.md`, latest user instruction.
- **Restate:** active main objective and active bounded task in one
  paragraph each.
- **Quality check:** objective matches user instruction + handoff; if
  conflict, STOP and ask user.

### Stage 3 — Source-of-Truth Check
- **Required inputs:** `00_CHARTER_AND_PROJECT_MAP.md` §B (source-of-truth
  matrix).
- **For each claim needed:** identify which evidence type it is, point to
  the correct canonical file, mark unverified claims as `UNVERIFIED` or
  `HYPOTHESIS`.
- **Prohibited:** relying on memory/narrative from past sessions as
  verified fact.
- **Output:** evidence-to-claim mapping for the active task.

### Stage 4 — Rabbit-Hole Check
- **Required inputs:** `03_PROPOSALS_AND_RABBIT_HOLES.md` §B.
- **For any new exploration branch:** build a quick Exploration Card (RH
  entry) assessing relevance, EV, evidence quality, cost, overfit risk,
  cheaper alternative, stop conditions.
- **Quality check:** any branch that fails more than 2 of the 10 rabbit-
  hole criteria must be TIMEBOXED, PARKED, or STOPed before consuming
  large context.

### Stage 5 — Bounded Plan
- **Required inputs:** batch plan (02_REGISTERS §G), next action in
  handoff.
- **State:** which batches will be touched this session, what WILL NOT be
  done, approval gates required, time/context budget, stop conditions.
- **Quality check:** one active bounded task only; plan fits within
  POL-01 / 25-file chunk limits where uploads are involved.

### Stage 6 — Evidence Collection
- **Allowed:** read-only inspection of planned batches, sha256 where
  useful, selective grep, targeted data queries.
- **Prohibited:** project code execution (without CP), modification, bulk
  reads outside planned batches.
- **Output:** evidence records (CLM-* entries in 02_REGISTERS §B) with
  paths/hashes.

### Stage 7 — Analysis or Candidate Work
- **Allowed:** analysis, writing, spec/template creation, candidate code
  OUTSIDE the project tree (if approved by CP for the OS only), OS
  register updates.
- **Prohibited (M0–M3):** modifying existing strategy code, EAs, configs,
  or data without an approved CP.
- **Output:** analysis notes, candidate artifacts (in OS only at M0).

### Stage 8 — Appropriate Reproducible Validation
- **Required when any change is proposed:** validation plan per CP (e.g.,
  parity check, stability run, WF fold count, holdout embargo check).
- **For research / new indicators:** apply causal (shift-1) entry, ≥5-fold
  WF, holdout untouched predeclared, rabbit-hole gate passed.
- **For OS/documentation changes:** self-test (§32 of master prompt).
- **Prohibited:** declaring a candidate "working" without validation.

### Stage 9 — Decision or Change Proposal
- If work produces a project change: draft a CP per template in
  03_ §A. Mark DRAFT/PROPOSED.
- If work is OS-only maintenance: update the relevant registers, close
  the operation in OP journal, checkpoint.
- **Prohibited:** self-approving; no silent edits to project files.

### Stage 10 — User Approval if Required
- Any CP must be presented to the user using the format in 03_ §A with
  explicit `APPROVE: CP-xxx-N` / `REJECT: CP-xxx-N` / `DEFER: CP-xxx-N`
  options.
- Ambiguous approval → ask. Approval binds exactly to CP ID + revision.

### Stage 11 — Checkpoint
- Update OS registers, OP journal (mark COMPLETED/FAILED/ABORTED), Live
  Handoff, capacity status if changed.
- For OS-critical writes, prefer temp-write-and-replace if the toolchain
  supports it; M0 used direct writes because the OS was empty.
- **Do not** checkpoint with known-broken state unless FAILED/RECOVERY_REQUIRED
  is recorded and the next action is recovery.

### Stage 12 — Handoff
- Release active-writer status in `01_LIVE_HANDOFF.md`.
- One bounded next action stated (not multiple options).
- List files a new session must read first.
- Record explicit "no unauthorized project changes made" statement.

---

## B. Controlled Writing Standard

Use a practical clarity standard (inspired by ASD-STE100 principles; we do
not claim formal compliance). Use four modes:

### OPERATIONS MODE (commands, checklists, warnings, handoffs, proposals)
- Active voice. Direct verbs.
- One action per sentence where possible.
- Define terms. Use explicit paths, units, dates, values.
- Avoid vague pronouns ("it", "this", "that" without antecedent).
- Avoid decorative language. Prefer tables / checklists when clearer.

### EVIDENCE MODE (metrics, experiments, validation, incidents)
- Preserve numbers exactly. Preserve uncertainty (±, ranges, confidence).
- State assumptions and limitations explicitly.
- Link evidence (paths, hashes, IDs, dates).
- Distinguish observation, inference, hypothesis.
  - **Observation:** directly measured / read (e.g., "L3 header says orders=NONE").
  - **Inference:** derived from evidence + stated reasoning (e.g., "99.5% of
    demo/real trades within $0.40 friction tolerance → parity acceptable").
  - **Hypothesis:** prediction not yet validated (e.g., "Jul/Aug 2026 cooling
    may indicate regime rotation").

### RESEARCH MODE (strategy/regime/risk math, indicator logic)
- Allow detailed technical reasoning, math, hypothesis, statistical
  interpretation, regime nuance.
- Keep structured, evidence-linked, avoid narrative fluff.
- State overfit and data-snooping risks for any new idea.

### CODE MODE (when future CP approves code work)
- Use normal project-appropriate conventions. Do not force controlled
  English into code syntax.
- Require: clear names, focused functions, explicit inputs/outputs, doc-
  string stating assumptions and failure modes, reproducibility
  (seed/config/hash), predictable error handling.
- Every new module must list dependencies and be imported/tested before
  promotion.

### Two-layer answers
Use this answer structure when addressing the user:

```text
LAYER 1 — OPERATIONAL SUMMARY
- Status: ...
- Decision: ...
- Evidence: [IDs/paths]
- Risk: ...
- Next action: ...

LAYER 2 — TECHNICAL DETAIL (when needed)
- Calculations / rationale / assumptions / limitations / references /
  detailed findings.
```

Do not shorten away evidence, uncertainty, risk, or reproducibility in
the name of conciseness. A 5-line summary that hides the caveats is a
failed handoff.

---

## C. Session Quality Review

At session end, self-assess observable work (NOT hidden reasoning). Use
one of: `PASS`, `PASS_WITH_LIMITATIONS`, `NEEDS_REVIEW`, `BLOCKED`,
`POLICY_FAILURE`.

**Checklist:**
1. Was the main objective stated clearly at the start?
2. Were relevant source files read (not just memory)?
3. Were evidence and assumptions separated (EVIDENCE MODE)?
4. Was project coverage represented honestly (INVENTORIED_ONLY vs
   PARTIALLY_REVIEWED vs REVIEWED)?
5. Were conclusions validated appropriately?
6. Were trial history and holdout status considered where relevant?
7. Were Rabbit-Hole controls used for any new exploration?
8. Were unnecessary files (duplicates, caches, bulk reads) avoided?
9. Were capacity and persistence constraints respected?
10. Were approval gates followed (no self-approval, no silent edits)?
11. Is the handoff usable (one next action, files-to-read list, stop
    conditions)?
12. Were failures and unresolved risks recorded?

**M0 self-assessment: PASS_WITH_LIMITATIONS.**
- Passes gates 1–5, 7–12.
- Limitation on gate 6: historical trial count is ESTIMATED, not exact
  (pre-OS records incomplete).
- Limitation on coverage (gate 4): most batches are INVENTORIED_ONLY;
  only B001 partial deep review was done.
- No policy failures; no project files modified.

---

## D. Maturity Roadmap

The OS matures through five stages. Do NOT skip stages.

### M0 — Foundation (this build)
- Charter and project map.
- Live handoff.
- Authority matrix (in 00_ §B).
- Data registry (selected high-priority entries).
- Batch protocol.
- Proposal/approval controls.
- Recovery basics.

**M0 is now complete.**

### M1 — Controlled Research (next maturity; requires CP batch)
- Evidence and decision discipline (full CLM ledger with statuses).
- Experiment/trial register (machine-readable, cumulative-trial counter).
- Holdout/trial-count controls.
- Rabbit-Hole audit operationalized for every new branch.
- Regime/stability templates (DIAGNOSTIC_EX_POST vs DEPLOYABLE_EX_ANTE).
- CP-C-001 (DECISION_LOG schema), CP-C-003 (MT5 manifest), CP-C-009
  (dashboard upgrade) are candidates.

**M1 is NOT started.** It must be proposed via CP.

### M2 — Reproducible Lab
- Component records (cards for COMP-001..COMP-007 + future).
- Reproducibility identities (run_hash, code_hash, data_hash, config_hash).
- Robustness and regression checks.
- Recovery tests (rebuild CORE_BOOTSTRAP from scratch simulation).
- Combination governance (no brute-force combinations).

### M3 — Paper/Mock Readiness
- Promotion gates.
- Monitoring plan.
- Incident handling for shadow operation.
- Portfolio/router evaluation framework.
- Risk-off/no-trade controls formalized.

### M4 — Live-Readiness Governance (separate explicit approval)
- Live-deployment proposal.
- Credentials and security review.
- Monitoring and alerting.
- Rollback and kill-switch design.
- Legal/compliance review if applicable.

**M4 requires separate explicit user approval. Do not approach M4
before M1–M3 are mature AND the 4-week shadow demonstrates stable L1/L3
reconciliation.**

---

## E. Next-Session Bootstrap Prompt

Future sessions should start by pasting this checklist (mentally, not
necessarily into the chat) and answering each item before taking action:

```text
QUANTFORGE NEXT-SESSION BOOTSTRAP
1. Read 01_LIVE_HANDOFF.md, 00_CHARTER_AND_PROJECT_MAP.md, OS_BUILD_REPORT.md.
2. Check OS revision and active-writer status. If IN_PROGRESS operation exists,
   inspect outputs before retrying.
3. Restate the project objective and active bounded task in your own words.
4. For each claim you are about to rely on, identify the canonical source
   (00_ §B matrix). Mark memory-only claims UNVERIFIED/HYPOTHESIS.
5. State current evidence and uncertainty; do not hide gaps.
6. Run a Rabbit-Hole Check on every branch of work you plan.
7. Create a bounded plan: which batches, which files, what you will NOT do,
   stop conditions.
8. Do NOT edit or execute project code/data until approved by CP.
9. At end: update evidence, operation state, checkpoint, Live Handoff.
10. Release active-writer status.
```

---

## F. Deep Project Review Prompt

A future session (M1+) may run a bounded deep review. The review must:

1. Read the OS first and declare review scope/budget.
2. Inspect only relevant batches per 02_REGISTERS §G.
3. Identify: contradictions, stale documentation, missing evidence,
   invalid source-of-truth assumptions, data-lineage gaps, weak
   validation, research drift, unsafe commands/tool assumptions,
   unnecessary complexity, storage/context waste, recovery gaps,
   trading-research weaknesses, high-value improvement opportunities.
4. Output: new Improvement Backlog items (ranked) and Change Proposals.
5. NOT modify project files directly.
6. Stop at its budget or stop condition; update handoff.

Do not rely on model-strength labels; evaluate observable work only.

---

## G. Session-End Checklist

Use at every session close:

- [ ] Objective and task status updated in 01_LIVE_HANDOFF.md.
- [ ] Evidence (CLM-*) added or updated; assumptions stated.
- [ ] Operation states in 02_REGISTERS §H resolved or marked
      RECOVERY_REQUIRED/FAILED.
- [ ] Decisions recorded (appended to `memory/DECISION_LOG.jsonl` when
      they are project-wide decisions; OS-only process notes stay in OS).
- [ ] CPs drafted if needed; none self-approved.
- [ ] Incidents recorded if any occurred.
- [ ] Rabbit-Hole status updated (03_ §B).
- [ ] Capacity status updated in 04_ §D if materially changed.
- [ ] Exact next action stated (one bounded action, not a menu).
- [ ] Live Handoff released (active writer = NONE).
- [ ] Explicit statement recorded that no unauthorized project changes
      were made.

---

## H. Recovery Checklist

If a session crashes, context is lost, files appear corrupted, or the OS
is found in an inconsistent state:

- [ ] Locate latest consistent Project OS revision (check OP journal
      02_REGISTERS §H for last COMPLETED op).
- [ ] Read `01_LIVE_HANDOFF.md` at that revision.
- [ ] Inspect the Operation Journal to identify interrupted operations
      (IN_PROGRESS, ABORTED, RECOVERY_REQUIRED).
- [ ] Compare expected outputs vs actual files on disk.
- [ ] Do NOT automatically repeat completed operations.
- [ ] Identify missing or corrupted files; use 04_ §B Recovery Journal
      paths and hashes; for CORE_BOOTSTRAP files, check if user has
      local backup copies.
- [ ] Request re-upload where needed (do not try to reconstruct from
      memory).
- [ ] If regeneration is plausible and safe, verify regenerated output
      matches prior hashes/metrics before continuing.
- [ ] Record the incident in 02_REGISTERS §E with a prevention rule.
- [ ] Ask the user before any mutating recovery action (file restore,
      regeneration scripts, re-running EAs).

---

## I. Continuous Upgrade Protocol (CU)

Adopted from user-provided `DYNAMIC_QUANTFORGE_CONTINUOUS_UPGRADE_AUDIT_PROMPT.md`
(uploaded to `/home/user/uploads/`, 2026-08-15). This section integrates that
protocol into the OS without duplicating the full 971-line spec (which remains
in uploads as the long-form reference).

### I.1 Triggers (T1–T7)

A governed audit runs when any of these fires:

| ID | Trigger | Audit mode |
|---|---|---|
| T1 | Context rollover (continuation summary / reset indicator appears) | Rollover Reconciliation + Delta Audit |
| T2 | Bounded task / subject closure | Subject-Closure Audit (affected cone only) |
| T3 | Approved implementation completes or fails | Post-Change Validation + Regression Audit |
| T4 | Incident / contradiction / failed validation | Incident-Driven Audit |
| T5 | Material workspace/data change (new uploads, reports, caches, delivery files) | Data/Capacity Delta Audit |
| T6 | Maturity promotion (toward paper/mock/demo/live) | Promotion Readiness Audit |
| T7 | Explicit user command | As specified (`AUDIT: CONTEXT_ROLLOVER`, `AUDIT: FULL_SYSTEM`, `AUDIT: SUBSYSTEM <path>`, etc.) |

**Rule:** Do NOT deep-scan the entire project at every trigger. Use incremental
risk-based review: metadata deltas + highest-priority batch only, unless the
user explicitly requests `AUDIT: FULL_SYSTEM`. `NO_ACTIONABLE_CHANGE_FOUND` is a
valid result.

### I.2 Loop

Detect → Reconcile → Delta scan → Verify evidence → Identify real defects/
opportunities → Deduplicate → Classify → Rabbit-Hole → Proposal (or no-action)
→ Explicit approval → Implement approved scope only → Validate → Rollback if
required → Update OS → Checkpoint → Handoff.

### I.3 Audit output format

```
AUDIT TYPE:
SESSION / CONTEXT SOURCE:
SCOPE / BATCHES:
CURRENT OBJECTIVE:
STATE RECONCILIATION:
COVERAGE / DELTAS:

P0/P1 FINDINGS:
- [ID] [class] [priority] — description, evidence, proposal pointer

P2/P3 FINDINGS:
- ...

UNVERIFIED CANDIDATES:
- ...

DUPLICATES / EXISTING ITEMS:
- ...

PROPOSALS CREATED OR UPDATED:
- ...

NO-ACTION AREAS:
- ...

RABBIT-HOLE STATUS:
CAPACITY / RECOVERY STATUS:
ONE NEXT ACTION:
USER DECISION REQUIRED:
```

### I.4 Change classes (FIX / REVISION / MODIFICATION / OPTIMIZATION / MAINTENANCE /
EXPERIMENT / RETIRE_OR_ARCHIVE) and priorities (P0_CRITICAL … P4_SPECULATIVE)
follow the full spec in the upload. Status values: VERIFIED_DEFECT,
VERIFIED_OPPORTUNITY, PARTIAL, UNVERIFIED_CANDIDATE, CONTRADICTED,
DUPLICATE_EXISTING_ITEM, NOT_ACTIONABLE, DEFERRED.

### I.5 Integration with existing OS

- Rollover procedure (§6/§7 of the upload) aligns with what sessions CU-0 and
  M0B-ROLLOVER already performed; it is now formalized.
- No approval-free errata: aligns with D-001 (EXPEDITED ERRATA PROPOSAL only).
- Legacy pre-OS changes: aligns with D-007 (LP-* records in 02_ §H).
- Data/cache safety: aligns with D-003 (capacity PRESERVATION_RISK), AP-015,
  and CP-C-013.
- Trading safety is unchanged: no audit, fix, or compile authorizes broker
  access, attachment, order placement, or deployment.
- All project changes still require CP (or E-ERRATA) + explicit
  `APPROVE: CP-xxx-N`.

