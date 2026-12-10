# QuantForge Project OS — Proposals, Rabbit-Holes, Garage, Anti-Pattern
_OS revision: 3 (ONE-MACHINE integration, 2026-08-15). All three subsystems
(Project / OS / Dynamic Continuous Updater) are now permanently active;
see Charter §A._

This file contains:
- **A.** Change Proposal Queue (initially `NONE` — no project changes approved).
- **B.** Rabbit-Hole Audit for explorations detected at M0.
- **C.** `GARAGE_REPAIRABLE` (secondary disposition) and Evidence-Backed
  Anti-Pattern Register, both seeded with evidence-verified entries only.

---

## A. Change Proposal Queue

**Status at M0 rev-1 end:** No Change Proposal has been approved. 4 DRAFT
Expedited Errata slots reserved (E-ERRATA-L1-1..3, E-ERRATA-L3-1) for any
compile errors returned from the user's MetaEditor compile step; none are
filed yet. 15 CP-Candidate backlog entries. M0/M0b authorization was strictly
for building the isolated Project OS. Every desired project/workspace change
must become a separate CP (or E-ERRATA for trivial compile/typo fixes) with
its own ID, revision, affected-path list, evidence, validation plan, and
rollback, before any action is taken.

### Approval classes (per governance decision #1)

There is **no approval-free ERRATA class** for existing project files. Three
approval classes exist:

1. **Standard Change Proposal (CP-C-xxx):** any project/workspace change —
   new scripts, refactors, bug fixes, data moves, parameter changes, archive
   operations, code generation, etc. Requires the full CP template below and
   explicit `APPROVE: CP-xxx-N`.
2. **Expedited Errata Proposal (E-ERRATA-xxx):** compiler errors, typos, or
   minimal spec-conformance fixes ONLY. Must contain:
   - Exact paths and line numbers.
   - Exact textual change (before/after).
   - Original hash(es) of the file(s) being changed.
   - Behavioral-impact assertion ("no change to signal, risk, order logic,
     data flow, or validation method").
   - Compile / validation plan (e.g., "F7 compile zero errors; re-run
     LONGRUN parity expect 1143/1143 match").
   - Rollback plan (revert to recorded hash).
   - Explicit approval request (`APPROVE: E-ERRATA-xxx-N`).
   
   Even E-ERRATA requires explicit user approval. "Expedited" refers to
   shorter presentation, not self-approval.
3. **OS-internal maintenance (pre-authorized):** corrections inside
   `PROJECT_OS/` only — typos, register updates, new evidence IDs, checkpoint
   updates, handoff updates. These do not require a CP. This is the ONLY
   pre-authorized mutation, and it does NOT cover strategy, EA, config, data,
   or script edits outside PROJECT_OS/.

**Candidate CPs identified (NOT drafted, NOT approved) — backlog only:**

| CP-Candidate | Title | Rationale (evidence) | Effort | Risk |
|---|---|---|---|---|
| CP-C-001 | Governance-file integration: augment DECISION_LOG schema with cp_id/evidence/approval fields | Current JSONL has `date/decision/reason` only; future CPs need richer linkage | S | Low |
| CP-C-002 | Legacy handoff migration: compact REASONING_HANDOFF.md | 71 KB narrative; future sessions burn context re-reading it | M | Low (narrative is useful) |
| CP-C-003 | MT5 delivery manifest + sha256 | Hashes computed this M0; record as a signed manifest for MT5 delivery integrity | S | Low |
| CP-C-004 | L3 swap accrual O(1) fix (G-104) | L3 uses simple loop; Python `_swap_between` is the O(1) reference | M | Medium (must preserve parity, re-run LONGRUN) |
| CP-C-005 | StrategyTester EA fixes (lookback cap 5000, STOP_TIE ordering, ObjectsDeleteAll on deinit) | Known bugs in testing harness | M | Medium (test-only EA; must not alter L1/L3) |
| CP-C-006 | Real MultiTF recapture (G-501) | M1/M15/M30/H1/H4/D1 from real account lost; needed for long-term HTF regime research on real feed | S (user action) | Low |
| CP-C-007 | OS check tool (`tools/os_check.py`) | Validates OS integrity, checks hashes, detects unapproved edits | M | Low (new tool only; no existing changes) |
| CP-C-008 | Weekly reconciliation script | After 4-week shadow starts, automated comparison of QF_L1_*/QF_L3_* vs Python canonical | M | Medium (must not trade; read-only analytics) |
| CP-C-009 | Dashboard upgrade (deferred from M1) | `app.py` (22 KB) exists; refresh after OS matures | L | Medium |
| CP-C-010 | **[HIGH PRIORITY per decision #2]** MT5_DELIVERY vs `adapters/mt5/` lineage / warning marker | `adapters/mt5/` contains 42 legacy/V1.2.1/V1.3/V8/V8/V1.2.2-parallel copies that are NOT the canonical deliverable; risk of user grabbing wrong file. Proposal: add a one-line warning header to each legacy MQ5 + a LINEAGE.md in adapters/mt5/ (NOT moving or editing MT5_DELIVERY/). Does NOT move or delete files. | S (adds comment headers + one lineage doc) | Low (comments + new doc only, no behavioral change) |
| CP-C-011 | Research-lab promotion tool (`tools/promote.py`) | Automates promoting HX entries to COMP status after parity | M | Medium (must enforce rabbit-hole) |
| CP-C-012 | Recovery manifest / data-integrity audit | Produce sha256 + size for CORE_BOOTSTRAP and PERMANENT_CANONICAL sets | M | Low |
| CP-C-013 | **[HIGH PRIORITY per decision #3]** Capacity Preservation Proposal | Project root 44 MB + uploads 106 MB; ABSOLUTE_SIZE_ONLY (denominator UNKNOWN). Identify largest reproducible/generated artifacts, assess regeneration, propose staged quarantine only after approval. No rotation/archive/delete without approval. Avoid unnecessary large outputs meanwhile. | M | Low (proposal only initially; any execution is separately approved) |
| CP-C-014 | Trial archaeology batch | Reconstruct historical trial count/family mapping from REASONING_HANDOFF, uploads/, reports/; needed before any new optimization or DSR/PBO. Does NOT block compile or shadow. | M | Low (read-only review) |
| CP-C-015 | Buggy-lookahead-cache quarantine marker (NOT deletion) | `research/cache/regime_filter_cache_BUGGY_LOOKAHEAD_20260812.json` is 208 KB; active code does not load it (grep verified rev 1) but a future glob-pattern could. Add a `README_DO_NOT_LOAD.md` in `research/cache/` and/or rename via CP? (Decision: add a README marker only; do not rename/delete.) | S | Low (marker file only) |
| CP-C-016 | **[NEW CU-0 finding]** Collapse duplicate V122 parity JSONs | `reports/V122_PARITY_20260812_1958.json` and `…2032.json` are byte-identical (965 bytes). Propose: keep one canonical (later timestamp or single canonical name) and record it as a re-run in an audit log; verify no consumer references the deleted name. | S | Low (tiny size; correctness-preserving) |
| CP-C-017 | **[NEW CU-0 finding]** Template dedup in adapters/mt5/ | TRIPLE/V8 demo_reconciliation_template.csv and alert_parity_template.csv pairs are byte-identical (400 bytes total redundant). Replace with a single shared template (per-documentation, not per-strategy prefix). | S | Low |
| CP-C-018 | **[NEW rev3]** OS compaction playbook | Define a repeatable process for retiring long Build-Report addendums, rotating old audit records to `reports/os/` (a future folder, not created yet), and collapsing superseded register entries when the OS exceeds 700 KB (70% of 1 MiB soft budget). Prevents the OS from becoming its own context hog. | S | Low (procedural; no code) |

**Do not implement any of these.** Each must be drafted as a full CP using the
template below and presented for explicit `APPROVE: CP-xxx-N` before any action.

**CP template (for future use):**

```text
PROPOSED CHANGE: [CP-ID REVISION]
Title:
Status: DRAFT | PROPOSED | APPROVED | REJECTED | IMPLEMENTED | SUPERSEDED

SUMMARY:
[one paragraph]

POSITIVE POINTS:
- ...

NEGATIVE POINTS / RISKS:
- ...

EVIDENCE:
- CLM-xxx, ART-xxx, INC-xxx, path/to/artifact

FILES / COMPONENTS AFFECTED:
- exact paths, with current hashes

CURRENT BASELINE:
- current behavior, parameters, or structure

PROPOSED CHANGE:
- exact change

VALIDATION AND ACCEPTANCE:
- how success is measured, with specific commands/hashes/metrics

ROLLBACK:
- exact rollback procedure (revert + re-verify hashes)

RABBIT-HOLE STATUS:
- ON TRACK | WATCH | TIMEBOXED | PARKED | STOP

RECOMMENDATION:
- Approve / Reject / Defer / Analyze Further

USER DECISION REQUIRED:
Approve / Reject / Defer / Analyze Further
```

---

## B. Rabbit-Hole Audit

Explorations / branches to monitor. Each is a risk that future sessions must
evaluate before burning time/context:

| RH ID | Question / idea | Objective link | Expected value | Evidence it's real | Cost / context burden | Overfitting risk | Status | Stop / decision rule |
|---|---|---|---|---|---|---|---|---|
| RH-001 | Premature V1.2.2 retuning during first 1–2 weeks of shadow | Survives Jul/Aug cooling + real-friction shadow | NEGATIVE if done early; prevents honest observation | Jul/Aug cooling already observed (ATR $4.4–4.6, PF 1.24–1.31), tempting to "fix" | High (triggers re-parity, re-freeze, new version) | VERY HIGH — tuning on <30 trades is pure noise | STOP (hard) | No parameter changes until 4-week shadow completes AND parity reconciliation shows systematic drift > friction tolerance |
| RH-002 | Adding new indicators/filters "to push WR above 55%" | Improve WR while preserving PF | Low/negative unless WF validated | HX-004/HX-005 ER filter looked great until lookahead removed (INC-001) | Very high (new code, new MQ5, new parity tests) | HIGH (classic overfit vector) | STOP (hard) | Must go through hypothesis queue; 5-fold WF causal (shift-1) with worst-fold PF≥1.3, holdout WR≥53% |
| RH-003 | Bulk-reading all 106 MB of `/home/user/uploads/` | Curiosity / completeness | NEGATIVE | User reports UI freezes and chat overload (POL-01) | Very high (context + UI crashes) | N/A but causes operational failures | WATCH | POL-01 25-file chunk rule; stop when batch exceeds 30 files or 500 KB of doc text |
| RH-004 | Building dashboards / UI tools before M1 maturity | Project polish | Low | `app.py` exists; prior dashboard mentioned | Moderate (diverts time, adds code) | Low | PARKED | Deferred to CP-C-009; no dashboard work until M1 CP approved |
| RH-005 | Stacking V8 back on top of Triple | Diversify / recover V8 work | NEGATIVE | V8 failed balanced DD/PF/TPM gates (E-006) | High (reopens V8 parity work, adds portfolio complexity with no router) | HIGH (correlation/overlap unknown) | STOP (hard) | V8 archived; any V8 combination requires portfolio/router CP after a second independent strategy is validated |
| RH-006 | Brute-force exit/parameter sweeps (>500 evals) | "Optimize" parameters | NEGATIVE if unbounded | HX-001 exit-matrix (425-config CD) was done but produced no champion beating frozen V1.2.2 on holdout | Extreme (CPU + overfit + false discovery) | EXTREME (multiple testing without PBO/DSL) | WATCH | All sweeps must be predeclared, budgeted, use `core/rabbit_hole_guard.py` thresholds |
| RH-007 | Porting to additional instruments (GER40, BRENT, etc.) too early | Diversify | Low/negative while single-instrument validation incomplete | Brent/GER40 comparison reports exist in uploads | Moderate (new data, new calibration, new parity) | HIGH (regime/calibration assumptions don't transfer) | PARKED | Additional instruments require their own parity ladder starting from L0; no parallel work during V1.2.2 shadow |
| RH-008 | Real MultiTF recapture turns into a full data-pipeline rebuild | Data completeness | Low | Some MT5 CSVs lost (G-501) | Can expand into ingestion/ETL rabbit hole | N/A | WATCH | CP-C-006 must be strictly bounded: re-run existing capture scripts, no pipeline redesign |
| RH-009 | Research/cache cleanup spirals into directory restructure | Housekeeping | NEGATIVE | Large caches exist (`exit_matrix_cache.json` 527 KB, buggy lookahead cache 208 KB) | High (file moves risk breaking imports) | N/A | STOP (hard) in M0 | No moves/deletes outside OS during M0; cleanup later via staged deletion policy in 04_ §C |

---

## C. Garage and Evidence-Backed Anti-Pattern Register

Garage and Anti-Pattern are **secondary dispositions** — they do not move files
and they are not primary lifecycle categories. They are metadata statuses
helping future sessions avoid repeating known traps or prematurely writing off
repairable components.

### C.1 GARAGE_REPAIRABLE

Items inactive because they are broken, underperforming, incomplete, or blocked
but with a plausible repair path. **M0 seed is small (8 entries)**, all
evidence-verified. Further candidates go to UNVERIFIED_CANDIDATES below.

| Garage ID | Item type | Reference | Symptom | Evidence | Diagnosis (if uncertain marked "?") | Required repair | Re-evaluation trigger | Related CP | Disposition |
|---|---|---|---|---|---|---|---|---|---|
| G-101 | MQ5 EA | `MT5_DELIVERY/QF_Triple_SR_V1_2_2_StrategyTester.mq5` | InpLookbackBars=5000 cap limits visible history; STOP_TIE ordering may differ from V1.2.2 canonical; ObjectsDeleteAll on deinit may leak visuals | INC-001..004 compile incidents; prior-session bug report | Tester harness diverged from frozen signal/exit logic | Fix lookback to be dynamic or user-settable; match STOP_TIE ordering to L1/L3/Python; scope Object deletion to our objects only | When StrategyTester is needed for next visual parity check (likely after a new candidate or parameter change) | CP-C-005 | GARAGE_REPAIRABLE (test-only EA, not used for live/demo) |
| G-102 | Entry rule | HX-008-A / HX-008-C (early break exit bars 1–3; tighter BE@$8/$10/faster trail) | PF 1.45–1.47 / 1.33–1.41 vs baseline PF 1.50; lock too early kills runners | `reports/hx008_results.{json,md}` | Exits tested in isolation; variant A/C hurts expectancy | Do not pursue these variants as replacements; revisit only if co-developed with an entry-quality filter that demonstrably changes post-entry dynamics | A future candidate that materially changes entry distribution | CP deferred | REJECTED (not repairable in isolation) |
| G-103 | Entry filter | ER-style same-bar regime filter (HX-004/HX-005) | After fixing shift-1 lookahead, ER filter fails 5-fold WF (worst-fold PF 0.81–0.95, max DD 18–30%) | INC-001; HX-006/007 in `journal/hypothesis_queue.csv` | Filter was overfitted to trending Jun–Aug window; causal version does not generalize | Do not re-test ER thresholds 0.10–0.25 without materially new feature or data; test future causal filters on shifted signals with ≥5-fold WF and predeclared holdout | New feature set OR new 6+ months of out-of-era data | CP deferred | GARAGE_REPAIRABLE (rejected in current form; not forbidden) |
| G-104 | Logic bug (MQ5) | L3 swap accrual loop (`MT5_DELIVERY/QF_Triple_SR_V1_2_2_Level3_RealReadOnly.mq5`) | Loop-based swap vs Python O(1) `_swap_between`; minor precision drift possible on multi-day trades | Remembered in prior session; code not deeply re-read this M0 (marked PARTIAL at CLM-015) | Divergent implementations; PnL error small but affects long-shadow virtual equity | Replace loop with O(1) arithmetic; re-run LONGRUN; verify Python↔MQ5 swap parity | When L3 first-week ledger is received; if swap discrepancy is material | CP-C-004 | GARAGE_REPAIRABLE |
| G-105 | Data gap | Real MultiTF CSVs (M1/M15/M30/H1/H4/D1) | Lost in prior sandbox reset; limits HTF regime research on real feed | `data/raw/XAUUSD_o_*.csv` exist but their demo/real origin not audited this M0 (CLM-016 PARTIAL) | Sandbox persistence did not retain them | Re-run `QF_MultiTF_HistoryCapture.mq5` on real account; audit existing CSVs for provenance | When HTF regime research is next needed (M1+) | CP-C-006 | GARAGE_REPAIRABLE |
| G-106 | Research output | `research/cache/regime_filter_cache_BUGGY_LOOKAHEAD_20260812.json` | Known lookahead-contaminated cache (208 KB) | Filename + INC-001 evidence | Produce of buggy code; should not be used as input to anything | Verify no active script references it; rename/quarantine via CP; keep for forensics | When cache hygiene batch runs | CP deferred | GARAGE_REPAIRABLE (retained for audit trail) |
| G-107 | Data gap | Historical GOLD m5.txt spread ($0.35 mock) vs real median ($0.22) | Historical base uses mock spread; real-preflight uses measured $0.22 median | CLM-007 PARTIAL; parity report | Parity uses synthetic costs; future work should prefer real-spread replay | Maintain dual cost models; do not replace historical set; add real-spread flag to runs | Every new report must state which spread assumption is used | CP deferred | GARAGE_REPAIRABLE (not a bug, but an assumption to track) |
| G-108 | Monitoring EA | `MT5_DELIVERY/QF_Triple_SR_V1_2_2_VirtualExecutionMonitor.mq5` (8.7 KB) | Superseded by L3 RealReadOnly EA for shadow; legacy precursor | README_INSTALL.txt marks it legacy; L3 is the current deliverable | Older design, no per-trade regime context | Retain for reference; do not attach to real; archive via CP after shadow confirms L3 | After 4-week shadow completes without L3 issues | CP deferred | GARAGE_REPAIRABLE (retained legacy) |

### C.2 Evidence-Backed Anti-Pattern Register

Entries below are demonstrated failure modes for THIS project with specific
evidence. Each entry lists scope, evidence, conditions, failure mode, exceptions,
and reconsideration criteria. They are NOT universal eternal truths. Seed is 15
entries (verified by incidents/experiments in this project).

| AP ID | Precise scope | Evidence | Conditions when it applies | Failure mode | Known exceptions | Reconsideration criteria | Revival requires CP? |
|---|---|---|---|---|---|---|---|
| AP-001 | Same-bar future information used as entry signal (using close[j] / current-bar HTF indicator in entry decision at bar j) | INC-001 (HX-004/HX-005 ER filter); B1 lookahead fix in HX-008 | OHLC/bar-based strategies on closed bars | Inflated WR/PF (55% vs real 51%); fails WF after shift(1) correction | Within-bar/tick strategies explicitly designed for intrabar signals (not this project's model) | Materially new architecture with intrabar execution model; must demonstrate parity with tick-level replay | YES |
| AP-002 | Brute-force parameter grids / coordinate descent without pre-registration and trial budgeting | HX-001 exit_matrix 425-config CD; `core/rabbit_hole_guard.py` exists precisely to police this | Any sweep changing ≥2 params across ranges | Overfit to holdout; false discovery; wasted hours | Pre-registered, budgeted, rabbit-hole-gated sweeps (≤500 evals, 5-fold WF, holdout embargo) | New deflated-sharpe/PBO machinery installed with trial-count discipline | YES (proposal must document budget + method) |
| AP-003 | Adding chart-only / indicator-only "improvements" without backtest/parity | V8 development history (multiple indicator tweaks failing DD/PF gates) | Visual inspection on a single window | Selection bias; no measured edge; code churn | Exploratory single-session research intended only to generate a hypothesis card (NOT for promotion) | Promoted through lab lifecycle with pre-declared test | YES |
| AP-004 | Exit-only parameter tuning intended to "rescue" an entry edge | HX-001/002 exit matrix; best exit-only variant PF 1.48 / WR 51% still short of targets | When entries are not demonstrably causal | Moves reward/risk without improving hit rate; caps upside if TP tightens | An exit study that demonstrates PF lift in WF AND on holdout with documented entry-set unchanged | New entry-quality filter paired with exit retune (bounded) | YES |
| AP-005 | Every-tick StrategyTester mode for OHLC/bar-based strategies | Project experience: every-tick is slower, produces different fills vs MQ5 Open/Close model that VirtualBackfill uses for parity | V1.2.2 is an OHLC-bar strategy; entries at next bar open, stop wins ties on H/L | Fill-semantic mismatch breaks parity; slower runs hide overfit faster | Tick-based strategies (not applicable here) | Strategy moves to explicit intrabar model | YES |
| AP-006 | Fixed SL below ~$8–12 on M5 XAUUSD (0.01 lot) | M5 noise ~$4–5 ATR/bar; min-lot floor $0.01 means SL<$8 translates to a few bars of noise | M5 XAUUSD, 0.01–0.10 lot sizes, no intrabar entry filter | SL hit by noise; stress tests show PF collapse | Volatility regime contracts persistently below $2 ATR (not observed) | ATR measured over trailing 60 bars is structurally <$2 for ≥1 month; re-test causally | YES |
| AP-007 | `MqlTradeRequest req={0};` zero-init in `#property strict` MQL5 | INC-003 compile failure | MQL5 strict mode with enum fields | Compile error (cannot convert 0 to enum) | Non-strict mode; explicit per-field init | MQL compiler changes strict semantics (unlikely) | NO (just don't do it) |
| AP-008 | Scalar `MqlRates r0;` passed to `CopyRates(..., 0, 1, r0)` | INC-002 compile failure | MQL5 CopyRates expecting array destination | Compile error (cannot convert MqlRates to MqlRates&[]) | CopyRates handles scalar dest (never, in MQL5) | Never applies — always use `MqlRates r0[1];` | NO |
| AP-009 | `ObjectSetDouble(0, name, OBJPROP_TIME, 0, time)` for setting object time | Prior-session bug (remembered, see ARCHITECTURE_DECISIONS narrative) | MQL5 object time property | Objects don't render on correct bar; silent failure | None known — use ObjectSetInteger for OBJPROP_TIME | Only if MQL API semantics change | NO |
| AP-010 | Using `to` as variable name in MQL5 | Prior-session bug (reserved-word collision) | MQL5 tokenizer | Compile or silent semantic conflict | Case where `to` is not reserved (not in MQL5) | Never applies | NO |
| AP-011 | Applying a regime filter without WF + holdout on shifted (causal) signals | INC-001; HX-004/005/006 (ER filter) | Any regime/filter addition to an existing strategy | Spurious edge; look-ahead; overfit to recent window | Filter is pre-registered, causal, WF with worst-fold thresholds met, holdout untouched, MT5 parity locked | New dataset doubles available history; or new causal feature set with documented information time | YES |
| AP-012 | Extrapolating "hot regime" performance forward | Hot Oct25–Aug26 (1009 trades, $4070); Jul/Aug 2026 cooling already visible | Trending/low-spread environments | Overestimates expectancy; underestimates DD | Explicit regime detector passes AP-011 gauntlet AND is deployed as DEPLOYABLE_EX_ANTE with measured detection delay | Post-shadow evidence supports adaptive position sizing | YES |
| AP-013 | Using mock spread ($0.35) when real historical spread is available | Historical GOLD m5.txt uses mock $0.35; real-preflight median $0.22 | Reporting/stress-testing against real performance | Mis-stated net expectancy (real-spread run is $4,465 vs $4,121 mock) | Pre-2025 data where real spread unavailable | Real-spread tick capture extends backward | NO (use real spread whenever data exists) |
| AP-014 | Single-split holdout treated as definitive validation | HX-004/HX-005 looked great on single preflight holdout, failed WF | Holdout-only development | Single split may be lucky; multiple testing across trials | Data is too short for k-fold (e.g., <500 trades) AND analysis is explicitly labeled exploratory | Use ≥5-fold WF plus embargo; holdout only once predeclared | YES |
| AP-015 | Hiding, deleting, or omitting failed experiments from the record | HX-001 exit matrix, HX-004/HX-005 INVALIDATED entries kept; AP-002 brute force was logged | All research | False confidence; repeats mistakes; inflates apparent win rate | None | Never applies — failed experiments must be retained with reason for failure | NO (always log failures) |

### C.3 UNVERIFIED_CANDIDATES

The following items were mentioned in prior sessions as possible Garage or
Anti-Pattern entries but were NOT verified against actual files or evidence
during M0. They are parked here for future review batches to promote or
dismiss. Do NOT treat them as canonical problems or rules until verified.

**Garage UNVERIFIED (promote only with evidence during relevant batch):**
- G-201..G-206 (engine/refactor candidates): core modules that may have dead
  code, unclear imports, or overlap — not audited.
- G-301..G-304 (tests/validation): structured test framework absent; current
  validation is script-driven.
- G-401..G-406 (systems/pipelines): preflight/backfill pipeline fragility,
  manifest/version propagation, and parity-hash propagation gaps — not audited.
- G-502..G-503 (data gaps): any additional missing MultiTF or historical
  captures beyond G-105 — unverified.
- L3 EA features: per-trade ATR/spread/session/MFE extension logging
  implemented; verify with first-week CSV schema.

**Anti-Pattern UNVERIFIED (verify before promoting):**
- AP-U-001 Martingale / no-stop / averaging-down (not observed in this project;
  common-sense risk but no local evidence).
- AP-U-002 SL bypass / manual override (not observed).
- AP-U-003 Per-tick HTF indicator calls (not verified in any EA).
- AP-U-004 Bulk reads >200 files (user-reported UI pain; POL-01 codifies 25-file
  chunk for uploads; generalize only if project incidents confirm).
- AP-U-005 Raw chat logs as canonical project truth (uploads/ contains chat
  outputs; not currently used as canonical — verify).
- AP-U-006 Outputs in source dirs (research/cache/ is adjacent to source;
  acceptable per current structure; not a proven issue).
- AP-U-007 Duplicate CSVs (demo_preflight vs data/preflight suspected
  duplicates — not hashed).
- AP-U-008 Screenshots in uploads root (not observed this M0).
- AP-U-009 Building multiple EAs in parallel (current level-ladder policy
  already prevents this; AP-021 captures the V8+Triple stacking case).
- AP-U-010 Quarterly reporting pre-live (deferred by policy).
- AP-U-011 Sending V1.x MQ5 without parity lock (AP-023 sentinel; process
  already enforced by the parity ladder).
- AP-U-012 Research without rabbit-hole guard (already enforced by
  `core/rabbit_hole_guard.py` for code paths; markdown research must self-police).
- AP-U-013 Frozen parameter mutation without version+CP (AP-025 sentinel;
  already Charter policy).
