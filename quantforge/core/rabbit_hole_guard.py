"""Rabbit-hole guard — pre-research gate that kills time-wasting explorations
BEFORE they burn minutes/hours of compute or produce overfit garbage.

Every proposed change/hypothesis goes through evaluate() BEFORE any code is
written for it. If score < THRESHOLD it is auto-rejected and logged. The goal is
to stop the pattern where an indicator/filter looks great on a single window,
fails walk-forward, and we waste hours chasing it.

Usage (from any research script or before coding a new idea):
    from core.rabbit_hole_guard import evaluate, Verdict
    v = evaluate(name="ER filter",
                 causal_unit_tested=True,
                 params_changed=1,
                 features_added=1,
                 estimated_evals=500,
                 folds=5,
                 requires_new_mq5_code=True)
    if v.verdict != Verdict.APPROVED:
        print(v.reason); sys.exit(1)
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import json, time
from datetime import datetime, timezone

ROOT = Path(__file__).parents[1]
LOG = ROOT / "memory" / "RABBIT_HOLE_REJECTIONS.jsonl"


class Verdict(str):
    APPROVED = "APPROVED"
    CAUTION = "CAUTION"
    REJECTED = "REJECTED"


@dataclass
class RabbitHoleEvaluation:
    name: str
    verdict: str
    score: int
    reason: str
    proposed_at: str
    params_changed: int
    features_added: int
    estimated_evals: int
    folds: int
    causal_unit_tested: bool
    requires_new_mq5_code: bool

    def to_json(self):
        return json.dumps(asdict(self), default=str)


def evaluate(
    name: str,
    *,
    # Causality proof: have you written a unit test proving no future bar is read?
    # (e.g., shifting indicators by 1 bar and verifying signal parity against MQ5)
    causal_unit_tested: bool = False,
    # How many parameter values are changed from the frozen baseline (V1.2.2)?
    # Each new param is a degree of freedom that can overfit.
    params_changed: int = 0,
    # How many new indicator/filter features are added? Each feature is a DoF.
    features_added: int = 0,
    # Estimated number of evaluations the search will run.
    estimated_evals: int = 0,
    # Number of walk-forward folds you will run before looking at holdout.
    folds: int = 0,
    # Does this require new MQ5 code (vs just changing input defaults)?
    requires_new_mq5_code: bool = False,
    # Is this just a parameter change on frozen signals (not adding features)?
    parameter_only: bool = False,
) -> RabbitHoleEvaluation:
    score = 100
    penalties: list[str] = []
    verdict = Verdict.APPROVED

    # ---- HARD REJECTS (automatic, no appeal) ----
    if not causal_unit_tested and not parameter_only:
        score -= 100
        penalties.append("REJECT: new indicator/feature with NO causal unit test proving last-closed-bar alignment")
        verdict = Verdict.REJECTED
    if features_added > 1:
        score -= 80
        penalties.append(f"REJECT: adding {features_added} features at once (>1) — stack-overfit risk")
        verdict = Verdict.REJECTED
    if estimated_evals > 1000:
        score -= 80
        penalties.append(f"REJECT: {estimated_evals} evals budget (>1000) — brute force sweep pattern")
        verdict = Verdict.REJECTED
    if folds < 4 and not parameter_only:
        score -= 70
        penalties.append(f"REJECT: only {folds} WF folds (need ≥4 for new features)")
        verdict = Verdict.REJECTED

    # ---- PENALTIES (soft, lower score but may still pass) ----
    if params_changed > 3 and not parameter_only:
        score -= 30
        penalties.append(f"changing {params_changed} params at once; 1-at-a-time CD is safer")
        verdict = Verdict.CAUTION if verdict == Verdict.APPROVED else verdict
    if estimated_evals > 500:
        score -= 20
        penalties.append(f"{estimated_evals} evals (>500); prefer coordinate descent")
        verdict = Verdict.CAUTION if verdict == Verdict.APPROVED else verdict
    if requires_new_mq5_code and not causal_unit_tested:
        score -= 40
        penalties.append("requires new MQ5 code with no causal parity test")
        verdict = Verdict.CAUTION if verdict == Verdict.APPROVED else verdict
    if parameter_only and params_changed <= 2 and folds >= 4:
        score += 20
        penalties.append("parameter-only change on frozen signal — low risk")

    # Final threshold
    if score < 50:
        verdict = Verdict.REJECTED
    elif score < 75:
        verdict = Verdict.CAUTION

    now = datetime.now(timezone.utc).isoformat()
    ev = RabbitHoleEvaluation(
        name=name, verdict=verdict, score=score, reason="; ".join(penalties) or "OK",
        proposed_at=now, params_changed=params_changed, features_added=features_added,
        estimated_evals=estimated_evals, folds=folds,
        causal_unit_tested=causal_unit_tested,
        requires_new_mq5_code=requires_new_mq5_code,
    )

    # Log to append-only rejection log
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(ev.to_json() + "\n")
    return ev


def report_recent(n: int = 10) -> list[dict]:
    if not LOG.exists():
        return []
    lines = LOG.read_text().strip().split("\n")[-n:]
    return [json.loads(l) for l in lines if l.strip()]


if __name__ == "__main__":
    # Demo: evaluate the V1.3 components as they stood pre-audit
    print("=== RABBIT HOLE GUARD: evaluating known explorations ===\n")
    cases = [
        ("ER14 filter added to V1.2.2 (V1.3 RC1)",
         dict(causal_unit_tested=False, params_changed=6, features_added=1,
              estimated_evals=10_000 if False else 425, folds=4, requires_new_mq5_code=True)),
        ("HX002 exit-only retune (SL/TP/delay/mb on frozen signal)",
         dict(causal_unit_tested=True, params_changed=4, features_added=0,
              estimated_evals=425, folds=5, requires_new_mq5_code=False,
              parameter_only=True)),
        ("V8 stacking on Triple (multi-strategy)",
         dict(causal_unit_tested=False, params_changed=20, features_added=5,
              estimated_evals=5000, folds=0, requires_new_mq5_code=True)),
        ("ER filter WITH causal shift fix + 5-fold WF",
         dict(causal_unit_tested=True, params_changed=1, features_added=1,
              estimated_evals=200, folds=5, requires_new_mq5_code=True)),
    ]
    for name, kwargs in cases:
        v = evaluate(name, **kwargs)
        icon = {"APPROVED":"✅","CAUTION":"⚠️","REJECTED":"❌"}[v.verdict]
        print(f"{icon} [{v.score:3d}] {name}")
        if v.reason and v.reason != "OK":
            print(f"     {v.reason}")
        print()
