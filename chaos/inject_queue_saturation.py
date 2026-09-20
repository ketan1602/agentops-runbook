"""Chaos simulator: queue saturation failure mode.

5/10 runs succeed; 5/10 fail with TimeoutError.
Detected by: goal_completion_rate SLO (0.50 < 0.98).
"""
from __future__ import annotations

from harness_core import HarnessResult

_GOOD_OUTPUT = {
    "transaction_id": "TXN-QS-OK",
    "risk_score": 0.05,
    "fraud_signals": [],
    "decision": "approve",
    "confidence": 0.98,
    "reasoning": "Fast-path approval",
}

_LIFECYCLE_OK = [{"state": "INITIALISING"}, {"state": "READY"}, {"state": "RUNNING"}, {"state": "COMPLETED"}]
_LIFECYCLE_FAIL = [{"state": "INITIALISING"}, {"state": "READY"}, {"state": "RUNNING"}, {"state": "FAILED"}]


def simulate_queue_saturation(n_runs: int = 10) -> list[HarnessResult]:
    """Simulate queue saturation: 5 succeed, 5 fail with TimeoutError."""
    results: list[HarnessResult] = []
    for i in range(n_runs):
        success = i < 5
        results.append(HarnessResult(
            run_id=f"queue-sat-{i:02d}",
            success=success,
            output=_GOOD_OUTPUT if success else None,
            error=None if success else "APITimeoutError: Request timed out after 120s",
            error_type=None if success else "APITimeoutError",
            duration_ms=800 if success else 120000,
            token_usage={"total_tokens": 200} if success else {},
            cost_usd=0.001 if success else 0.0,
            lifecycle_states=_LIFECYCLE_OK if success else _LIFECYCLE_FAIL,
            retry_attempts=0,
            audit_events=[],
        ))
    return results
