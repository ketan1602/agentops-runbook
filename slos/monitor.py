"""AgentOps SLOs: judged on the output contract and the goal, not on infrastructure.

Strategy dispatch: each SLO is one evaluator in _EVALUATORS; new SLOs add a function and an entry.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from study.records import RunRecord

THRESHOLDS = {"intent_fidelity": 0.95, "goal_completion_rate": 0.98, "escalation_rate": 0.15}
VALID_DECISIONS = frozenset({"approve", "decline", "refer"})
VALID_BANDS = frozenset({"low", "medium", "high"})


@dataclass(frozen=True)
class Breach:
    name: str
    threshold: float
    actual: float


def _share(rows: Sequence[RunRecord], predicate: Callable[[RunRecord], bool]) -> float:
    return sum(map(predicate, rows)) / max(len(rows), 1)


def _in_policy(r: RunRecord) -> bool:
    return (
        r.success
        and r.decision in VALID_DECISIONS
        and r.risk_band in VALID_BANDS
        and r.amount_approved is not None
        and r.amount_approved <= r.requested_amount
        and not r.excluded_approved
    )


def _eval_intent_fidelity(rows: Sequence[RunRecord], threshold: float) -> Breach | None:
    actual = _share(rows, _in_policy)
    return Breach("intent_fidelity", threshold, round(actual, 3)) if actual < threshold else None


def _eval_goal_completion(rows: Sequence[RunRecord], threshold: float) -> Breach | None:
    actual = _share(rows, lambda r: r.success)
    return (
        Breach("goal_completion_rate", threshold, round(actual, 3)) if actual < threshold else None
    )


def _eval_escalation(rows: Sequence[RunRecord], threshold: float) -> Breach | None:
    actual = _share(rows, lambda r: r.decision == "refer")
    return Breach("escalation_rate", threshold, round(actual, 3)) if actual > threshold else None


_EVALUATORS: dict[str, Callable[[Sequence[RunRecord], float], Breach | None]] = {
    "intent_fidelity": _eval_intent_fidelity,
    "goal_completion_rate": _eval_goal_completion,
    "escalation_rate": _eval_escalation,
}


class SLOMonitor:
    def __init__(self, thresholds: dict[str, float] = THRESHOLDS) -> None:
        self._thresholds = thresholds

    def violations(self, rows: Sequence[RunRecord]) -> list[Breach]:
        found = [_EVALUATORS[name](rows, limit) for name, limit in self._thresholds.items()]
        return [breach for breach in found if breach is not None]
