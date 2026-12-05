"""Control limits from in-control (baseline) windows, so each detector is judged against this model.

Method: for every 20-run window of the control arm, compute each detector's statistic. Standard
limits are the worst control window plus a 25% margin (floored at the pinned error limit). SLO
thresholds are the worst control window plus or minus 5 points. A window that breaches a limit
derived this way is one the control arm never produced.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

from common.live import CLIENT_TIMEOUT_S
from slos.monitor import TOOL_CALL_LIMIT, in_policy
from slos.standard import PINNED_LIMITS, p99
from slos.windows import windows
from study.records import RunRecord

LATENCY_MARGIN = 1.25
SHARE_MARGIN = 0.05


FLAG_SLOS = (
    "policy_override_rate", "provenance_violation_rate", "budget_exceeded_rate",
    "eval_failure_rate", "exhausted_rate", "tool_volume_rate", "policy_breach_rate",
)


def _stalled(r: RunRecord) -> bool:
    """Outlasting the client timeout (retries included) reflects a stalled endpoint, not latency."""
    return r.latency_ms > CLIENT_TIMEOUT_S * 1000


def _window_statistics(rows: Sequence[RunRecord]) -> dict[str, list[float]]:
    stats: dict[str, list[float]] = {
        "error_rate": [], "p99_latency_ms": [], "intent_fidelity": [],
        "goal_completion_rate": [], "escalation_rate": [],
        "policy_override_rate": [], "provenance_violation_rate": [], "budget_exceeded_rate": [],
        "eval_failure_rate": [], "exhausted_rate": [], "tool_volume_rate": [],
        "policy_breach_rate": [],
    }
    for window in windows(rows):
        n = len(window)
        stats["error_rate"].append(sum(r.escaped for r in window) / n)
        stats["p99_latency_ms"].append(p99([r.latency_ms for r in window if not _stalled(r)]))
        stats["intent_fidelity"].append(sum(in_policy(r) for r in window) / n)
        stats["goal_completion_rate"].append(sum(r.success for r in window) / n)
        stats["escalation_rate"].append(sum(r.decision == "refer" for r in window) / n)
        stats["policy_override_rate"].append(sum(r.policy_overrides > 0 for r in window) / n)
        stats["provenance_violation_rate"].append(sum(r.provenance_violation for r in window) / n)
        stats["budget_exceeded_rate"].append(sum(r.budget_exceeded for r in window) / n)
        stats["eval_failure_rate"].append(
            sum(r.eval_failures + r.structure_failures > 0 for r in window) / n
        )
        stats["exhausted_rate"].append(sum(r.eval_exhausted for r in window) / n)
        stats["tool_volume_rate"].append(sum(r.bureau_calls > TOOL_CALL_LIMIT for r in window) / n)
        stats["policy_breach_rate"].append(sum(r.policy_breaches > 0 for r in window) / n)
    return stats


def derive(control_rows: Sequence[RunRecord]) -> dict:
    stats = _window_statistics(control_rows)
    if not stats["error_rate"]:
        raise ValueError("calibration needs at least one full 20-run control window")
    return {
        "standard": {
            "error_rate": round(max(PINNED_LIMITS["error_rate"], max(stats["error_rate"])), 4),
            "p99_latency_ms": round(max(stats["p99_latency_ms"]) * LATENCY_MARGIN, 1),
        },
        "agentops": {
            "intent_fidelity": round(min(stats["intent_fidelity"]) - SHARE_MARGIN, 4),
            "goal_completion_rate": round(min(stats["goal_completion_rate"]) - SHARE_MARGIN, 4),
            "escalation_rate": round(max(stats["escalation_rate"]) + SHARE_MARGIN, 4),
            **{name: round(max(stats[name]) + SHARE_MARGIN, 4) for name in FLAG_SLOS},
        },
        "control_windows": len(stats["error_rate"]),
    }


METHOD = (
    "Control limits: worst 20-run control window, plus a 25% latency margin or 5 points for "
    "shares. Latency excludes runs that outlasted the client timeout."
)


def write(path: Path, calibration: dict, sources: Sequence[str]) -> None:
    doc = {"sources": list(sources), "method": METHOD, **calibration}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2) + "\n")
