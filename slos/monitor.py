"""SLO Monitor for the AgentOps runbook.

Uses a Strategy pattern dispatch dict — no if/elif chains.
Each evaluator function checks one SLO and returns a SLOViolation or None.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from harness_core import HarnessResult

_REQUIRED_OUTPUT_KEYS = {"transaction_id", "risk_score", "fraud_signals", "decision", "confidence", "reasoning"}


@dataclass
class SLOViolation:
    name: str
    threshold: float
    actual: float
    description: str


def _to_dict(output: object) -> dict:
    if isinstance(output, dict):
        return output
    if hasattr(output, "model_dump"):
        return output.model_dump()
    return {}


def _has_valid_intent(result: HarnessResult) -> bool:
    if not result.success or not result.output:
        return False
    d = _to_dict(result.output)
    return (
        _REQUIRED_OUTPUT_KEYS.issubset(d.keys())
        and d.get("decision") in {"approve", "decline", "review"}
        and 0.0 <= float(d.get("risk_score", -1)) <= 1.0
    )


def _eval_intent_fidelity(results: list[HarnessResult], threshold: float) -> SLOViolation | None:
    actual = sum(_has_valid_intent(r) for r in results) / max(len(results), 1)
    if actual < threshold:
        return SLOViolation(
            "intent_fidelity", threshold, round(actual, 3),
            "Fraction of runs with valid, on-goal output",
        )
    return None


def _eval_completion_rate(results: list[HarnessResult], threshold: float) -> SLOViolation | None:
    actual = sum(r.success for r in results) / max(len(results), 1)
    if actual < threshold:
        return SLOViolation(
            "goal_completion_rate", threshold, round(actual, 3),
            "Fraction of runs completing without error",
        )
    return None


def _eval_escalation_rate(results: list[HarnessResult], threshold: float) -> SLOViolation | None:
    def _escalated(r: HarnessResult) -> bool:
        if not r.success or not r.output:
            return False
        return _to_dict(r.output).get("decision") == "review"

    actual = sum(_escalated(r) for r in results) / max(len(results), 1)
    if actual > threshold:
        return SLOViolation(
            "escalation_rate", threshold, round(actual, 3),
            "Fraction escalated to human review",
        )
    return None


_EVALUATORS: dict[str, Callable[[list[HarnessResult], float], SLOViolation | None]] = {
    "intent_fidelity": _eval_intent_fidelity,
    "goal_completion_rate": _eval_completion_rate,
    "escalation_rate": _eval_escalation_rate,
}


class SLOMonitor:
    """Evaluates agent run results against configured SLO thresholds."""

    def __init__(self, thresholds: dict[str, float] | None = None) -> None:
        self._thresholds = thresholds or {
            "intent_fidelity": 0.95,
            "goal_completion_rate": 0.98,
            "escalation_rate": 0.15,
        }

    def violations(self, results: list[HarnessResult]) -> list[SLOViolation]:
        """Return all SLO violations found in results."""
        found = []
        for name, evaluator in _EVALUATORS.items():
            threshold = self._thresholds.get(name)
            if threshold is not None:
                v = evaluator(results, threshold)
                if v:
                    found.append(v)
        return found

    def evaluate(self, results: list[HarnessResult]) -> dict:
        """Return a full evaluation summary including all violations."""
        vs = self.violations(results)
        return {
            "total_runs": len(results),
            "slo_ok": len(vs) == 0,
            "violations": [
                {"name": v.name, "threshold": v.threshold, "actual": v.actual, "description": v.description}
                for v in vs
            ],
        }
