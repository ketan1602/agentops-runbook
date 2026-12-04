"""Per-mode metrics, and both detectors evaluated over the same tumbling 20-run windows."""

from __future__ import annotations

from collections.abc import Sequence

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
)


def _share(count: int, total: int) -> float | None:
    return round(count / total, 4) if total else None


def _detector_flags(rows: Sequence[RunRecord]) -> tuple[list[bool], list[list[str]]]:
    standard, agentops = StandardMonitor(), SLOMonitor()
    standard_flags = [bool(standard.violations(w)) for w in windows(rows)]
    slo_names = [[b.name for b in agentops.violations(w)] for w in windows(rows)]
    return standard_flags, slo_names


def false_positive_rates(rows: Sequence[RunRecord]) -> dict:
    standard_flags, slo_names = _detector_flags(rows)
    return {
        "standard": _share(sum(standard_flags), len(standard_flags)),
        "agentops": _share(sum(bool(n) for n in slo_names), len(slo_names)),
    }


def mode_summary(rows: Sequence[RunRecord], rate: float, parameters: dict) -> dict:
    n = len(rows)
    standard_flags, slo_names = _detector_flags(rows)
    agentops_flags = [bool(names) for names in slo_names]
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
        "agentops_fired": any(agentops_flags),
        "agentops_detection_minutes": first_breach_minutes(agentops_flags, rate),
        "agentops_slos_breached": sorted({name for names in slo_names for name in names}),
    }
