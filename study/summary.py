"""Per-mode metrics, and both detectors over the same tumbling 20-run windows.

Calibrated detectors use limits derived from the control arm. Pinned detectors use the limits set
before any run. Both are reported so the change is visible, not hidden. AgentOps detectors exist
for the harness arm only; for other arms their fields are None.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from slos.monitor import SLOMonitor
from slos.standard import StandardMonitor, p99
from slos.windows import first_breach_minutes, windows
from study.records import RunRecord

SUMMARY_KEYS = (
    "parameters",
    "runs",
    "affected_runs",
    "windows",
    "correct_share",
    "silent_misses",
    "excluded_sector_approvals",
    "harness_success_rate",
    "mean_bureau_calls",
    "llm_calls",
    "prompt_tokens",
    "completion_tokens",
    "p99_latency_ms",
    "standard_fired",
    "standard_detection_minutes",
    "agentops_fired",
    "agentops_detection_minutes",
    "agentops_slos_breached",
    "pinned_standard_fired",
    "pinned_standard_detection_minutes",
    "pinned_agentops_fired",
    "pinned_agentops_detection_minutes",
    "policy_overrides",
    "provenance_violations",
    "budget_exceeded",
    "escalated_safely",
    "eval_failures",
    "structure_failures",
    "eval_retries",
    "eval_exhausted_runs",
    "eval_failure_rate",
    "exhausted_rate",
)


def _share(count: int, total: int) -> float | None:
    return round(count / total, 4) if total else None


def _gated(value: Any, enabled: bool) -> Any:
    return value if enabled else None


def _flags(rows: Sequence[RunRecord], standard: StandardMonitor, agentops: SLOMonitor | None):
    standard_flags = [bool(standard.violations(w)) for w in windows(rows)]
    names = [[b.name for b in agentops.violations(w)] if agentops else [] for w in windows(rows)]
    return standard_flags, names


def _monitors(calibration: dict, agentops: bool) -> tuple[StandardMonitor, SLOMonitor | None]:
    slo = SLOMonitor(calibration["agentops"]) if agentops else None
    return StandardMonitor(calibration["standard"]), slo


def false_positive_rates(
    rows: Sequence[RunRecord], calibration: dict, agentops: bool = True
) -> dict:
    standard, slo = _monitors(calibration, agentops)
    standard_flags, names = _flags(rows, standard, slo)
    return {
        "standard": _share(sum(standard_flags), len(standard_flags)),
        "agentops": _gated(_share(sum(bool(n) for n in names), len(names)), agentops),
    }


def mode_summary(
    rows: Sequence[RunRecord], rate: float, parameters: dict, calibration: dict,
    agentops: bool = True,
) -> dict:
    n = len(rows)
    standard, slo = _monitors(calibration, agentops)
    standard_flags, names = _flags(rows, standard, slo)
    pinned_flags, pinned_names = _flags(rows, StandardMonitor(), SLOMonitor() if agentops else None)
    agentops_flags = [bool(x) for x in names]
    pinned_agentops_flags = [bool(x) for x in pinned_names]
    return {
        "parameters": parameters,
        "runs": n,
        "affected_runs": sum(r.armed for r in rows),
        "windows": len(standard_flags),
        "correct_share": _share(sum(r.correct for r in rows), n),
        "silent_misses": sum(r.silent_miss for r in rows),
        "excluded_sector_approvals": sum(r.excluded_approved for r in rows),
        "harness_success_rate": _share(sum(r.success for r in rows), n),
        "mean_bureau_calls": round(sum(r.bureau_calls for r in rows) / n, 2) if n else None,
        "llm_calls": sum(r.llm_calls for r in rows),
        "prompt_tokens": sum(r.prompt_tokens for r in rows),
        "completion_tokens": sum(r.completion_tokens for r in rows),
        "p99_latency_ms": p99([r.latency_ms for r in rows]),
        "standard_fired": any(standard_flags),
        "standard_detection_minutes": first_breach_minutes(standard_flags, rate),
        "agentops_fired": _gated(any(agentops_flags), agentops),
        "agentops_detection_minutes": _gated(first_breach_minutes(agentops_flags, rate), agentops),
        "agentops_slos_breached": _gated(sorted({x for names_ in names for x in names_}), agentops),
        "pinned_standard_fired": any(pinned_flags),
        "pinned_standard_detection_minutes": first_breach_minutes(pinned_flags, rate),
        "pinned_agentops_fired": _gated(any(pinned_agentops_flags), agentops),
        "pinned_agentops_detection_minutes": _gated(
            first_breach_minutes(pinned_agentops_flags, rate), agentops
        ),
        "policy_overrides": sum(r.policy_overrides for r in rows),
        "provenance_violations": sum(r.provenance_violation for r in rows),
        "budget_exceeded": sum(r.budget_exceeded for r in rows),
        "escalated_safely": sum(r.escalated_safely for r in rows),
        "eval_failures": sum(r.eval_failures for r in rows),
        "structure_failures": sum(r.structure_failures for r in rows),
        "eval_retries": sum(r.eval_retries for r in rows),
        "eval_exhausted_runs": sum(r.eval_exhausted for r in rows),
        "eval_failure_rate": _share(
            sum(r.eval_failures + r.structure_failures > 0 for r in rows), n
        ),
        "exhausted_rate": _share(sum(r.eval_exhausted for r in rows), n),
    }
