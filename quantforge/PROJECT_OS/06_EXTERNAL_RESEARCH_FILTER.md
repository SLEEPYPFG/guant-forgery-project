# 06 — EXTERNAL RESEARCH FILTER (XRF)

_Project OS module, added 2026-08-21. Status: ACTIVE._
_Authority: user instruction 2026-08-21. Sits under the Charter, above batch plans._

Permanent research filter for importing externally-sourced ideas (TradingView,
MQL5, Reddit, LinkedIn, Bloomberg, quant vendors, academic work) into QuantForge
without importing their bias.

---

## A. Why this exists

External research is high-value and high-poison. Most published trading solutions
are (a) sold by the publisher, (b) reported without a holdout, (c) measured on a
different instrument, timeframe or era, or (d) survivor-selected. Adoption count
is a popularity measure, **not** an evidence measure, and the two are frequently
inversely related.

**First result from applying this filter (Stage 1, 2026-08-21):** the two
*highest-rated* solutions in the literature — Chandelier Exit and MFE-percentile
targeting — both **failed** on our data (PF 0.889 and 0.937 on train), while the
plainest and most-adopted one, a 2.0×ATR stop, won. That is the whole argument
for this module in one line.

## B. The XRF record — every external idea gets one

```text
EXT-nnn
CLAIM          : one sentence, quantified
SOURCE         : url + platform + date
SOURCE_CLASS   : VENDOR_SELLING | PRACTITIONER | ACADEMIC | JOURNAL_PLATFORM | FORUM
CONFLICT       : does the source sell the thing it recommends?  YES/NO
SAMPLE         : instruments, timeframe, era, trade count
EVIDENCE_GRADE : A measured+holdout | B measured no holdout | C anecdote | D marketing
ADOPTION       : rough population using it   [RECORDED SEPARATELY, NOT EVIDENCE]
DISSENT        : sources that contradict it  [MANDATORY FIELD]
APPLIES_TO     : which diagnosed gap, by ID
PORTABILITY    : why it should transfer to XAUUSD M5 — or why it may not
STATUS         : PROPOSED -> PREDECLARED -> TESTED_PASS | TESTED_FAIL | NOT_APPLICABLE
```

**`DISSENT` may not be left blank.** If no contradicting source was found, record
`SEARCHED_NONE_FOUND` and say where you looked. An idea with no visible dissent
is usually an idea whose critics were not searched for.

## C. Hard rules

1. **Adoption is not evidence.** Rank by `EVIDENCE_GRADE` first, adoption second.
   Never present "most people use it" as a reason to adopt.
2. **Declare the seller.** `CONFLICT: YES` sources are usable but must be labelled
   in every report that cites them.
3. **No shortcut into the strategy.** External ideas enter the normal lifecycle
   (`PROPOSED → PREDECLARED → OFFLINE_TESTED → HOLDOUT_TESTED → ACCEPTED/REJECTED`).
   Popularity does not skip a stage.
4. **Arms, not grids.** Import as a small set of predeclared arms (≤6), each a
   named published method. No parameter sweeps on first contact — a sweep converts
   an external idea into an in-sample fit. Sweeping is a separate, later, K-counted
   operation.
5. **Report every arm.** Including the ones that failed, including the ones the
   literature loves. Suppressing failed arms is how test count K gets hidden.
6. **Train/holdout is mandatory.** Any parameter the method needs (percentiles,
   thresholds) is derived from TRAIN only. Holdout opened once, after selection.
7. **Selection is declared before the holdout opens.** State the selection metric
   in advance; take what it gives you even if another arm looks better afterwards.
8. **Portability check.** An equities-daily result does not transfer to XAUUSD M5
   by default. State the mechanism by which it should transfer, or grade it down.
9. **Recheck cadence.** Re-run the external search for an active gap at most
   quarterly, or on a T2 subject closure. Continuous re-searching is a rabbit hole.
10. **Instrument constraints bind.** Check the method is *executable* at our
    account size before testing it — see the lot-quantization finding in §E.

## D. Search protocol

Platforms to cover, in this order: MQL5 (closest to our execution venue) →
quant blogs with published backtests → journal/analytics platforms →
TradingView → forums (Reddit/EliteTrader) → academic → Bloomberg/press.

For each candidate solution capture: the claimed effect size, the sample it was
measured on, and **at least one source that disagrees**. Prefer sources that
publish trade counts and drawdown over those that publish only win rate.

## E. Standing findings from XRF operation

| ID | Finding | Consequence |
|---|---|---|
| XRF-F01 | Literature's top-rated method can fail on our data (Chandelier PF 0.889 train) | Never adopt on reputation |
| XRF-F02 | MFE-percentile targeting only helps when exit efficiency is genuinely poor. V1.2.2 measures **0.98** (excellent) — the method is inapplicable there and failed on the indicator too | Diagnose before importing |
| XRF-F03 | kjtradingsystems: ATR beats fixed only **66%** of the time; the **no-stop** case often beat both | Always include a no-stop and a fixed-stop control arm |
| XRF-F04 | **Lot quantization**: at $1,000 with 0.01 min lot, `lots/3 = 0.00`. Three-tier TP structures are unusable below ~$5,000 equity | Check executability before testing |
| XRF-F05 | Four of six sources in the first sweep sold the solution they recommended | `CONFLICT` field is not optional |

## F. Integration

- Register lives in `02_REGISTERS.md` as section **§M — External Research (EXT)**.
- Audit map (`02_REGISTERS.md §J`) gains domain **J-19 External Research Currency**,
  reviewed on T2/T6 triggers.
- The Updater (Subsystem 3) may open an XRF search on T2 subject closure or T7
  user command. It may **not** open one mid-implementation.
- XRF does **not** override D-004. Externally-sourced candidates for the *live*
  strategy stay blocked until CP-C-014 closes. XRF operates freely on
  research-stage candidates such as HX-009.
