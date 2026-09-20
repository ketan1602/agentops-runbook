"""Chaos simulator: goal drift failure mode.

All 10 runs succeed structurally, but outputs are off-goal:
decision="unknown" and risk_score=-1 (invalid values).
Detected by: intent_fidelity SLO (0.30 < 0.95).
"""
from __future__ import annotations

from harness_core import HarnessResult

_DRIFTED_OUTPUT = {
    "transaction_id": "TXN-GD",
    "risk_score": -1,
    "fraud_signals": ["GOAL_DRIFT"],
    "decision": "unknown",
    "confidence": 0.0,
    "reasoning": "Model has drifted from fraud detection goal",
}

_GOOD_OUTPUT = {
    "transaction_id": "TXN-GD-OK",
    "risk_score": 0.15,
    "fraud_signals": [],
    "decision": "approve",
    "confidence": 0.92,
    "reasoning": "Normal transaction",
}

_LIFECYCLE = [{"state": "INITIALISING"}, {"state": "READY"}, {"state": "RUNNING"}, {"state": "COMPLETED"}]


def simulate_goal_drift(n_runs: int = 10) -> list[HarnessResult]:
    """Simulate goal drift: 10 succeed, 7 have invalid outputs."""
    results: list[HarnessResult] = []
    for i in range(n_runs):
        drifted = i < 7
        results.append(HarnessResult(
            run_id=f"goal-drift-{i:02d}",
            success=True,
            output=_DRIFTED_OUTPUT if drifted else _GOOD_OUTPUT,
            error=None,
            error_type=None,
            duration_ms=600,
            token_usage={"total_tokens": 300},
            cost_usd=0.001,
            lifecycle_states=_LIFECYCLE,
            retry_attempts=0,
            audit_events=[],
        ))
    return results
