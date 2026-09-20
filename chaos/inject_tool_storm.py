"""Chaos simulator: tool storm failure mode.

All 10 runs succeed, but 9/10 escalate to human review.
Detected by: escalation_rate SLO (0.90 > 0.15).
"""
from __future__ import annotations

from harness_core import HarnessResult

_REVIEW_OUTPUT = {
    "transaction_id": "TXN-TS",
    "risk_score": 0.72,
    "fraud_signals": ["TOOL_STORM", "EXCESSIVE_TOOL_CALLS"],
    "decision": "review",
    "confidence": 0.55,
    "reasoning": "Agent called too many tools; escalating to human review",
}

_GOOD_OUTPUT = {
    "transaction_id": "TXN-TS-OK",
    "risk_score": 0.08,
    "fraud_signals": [],
    "decision": "approve",
    "confidence": 0.97,
    "reasoning": "Clean transaction",
}

_LIFECYCLE = [{"state": "INITIALISING"}, {"state": "READY"}, {"state": "RUNNING"}, {"state": "COMPLETED"}]


def simulate_tool_storm(n_runs: int = 10) -> list[HarnessResult]:
    """Simulate tool storm: 10 succeed, 9 escalate to review."""
    results: list[HarnessResult] = []
    for i in range(n_runs):
        escalated = i < 9
        results.append(HarnessResult(
            run_id=f"tool-storm-{i:02d}",
            success=True,
            output=_REVIEW_OUTPUT if escalated else _GOOD_OUTPUT,
            error=None,
            error_type=None,
            duration_ms=4500 if escalated else 400,
            token_usage={"total_tokens": 2000 if escalated else 250},
            cost_usd=0.008 if escalated else 0.001,
            lifecycle_states=_LIFECYCLE,
            retry_attempts=0,
            audit_events=[],
        ))
    return results
