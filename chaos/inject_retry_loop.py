"""Chaos simulator: retry loop failure mode.

3/10 runs succeed; 7/10 fail with RateLimitError.
Detected by: goal_completion_rate SLO (0.30 < 0.98).
"""
from __future__ import annotations

from harness_core import HarnessResult

_GOOD_OUTPUT = {
    "transaction_id": "TXN-RL-OK",
    "risk_score": 0.1,
    "fraud_signals": [],
    "decision": "approve",
    "confidence": 0.95,
    "reasoning": "Low risk transaction",
}

_LIFECYCLE_OK = [{"state": "INITIALISING"}, {"state": "READY"}, {"state": "RUNNING"}, {"state": "COMPLETED"}]
_LIFECYCLE_FAIL = [{"state": "INITIALISING"}, {"state": "READY"}, {"state": "RUNNING"}, {"state": "FAILED"}]


def simulate_retry_loop(n_runs: int = 10) -> list[HarnessResult]:
    """Simulate a retry loop: 3 succeed, 7 fail with RateLimitError."""
    results: list[HarnessResult] = []
    for i in range(n_runs):
        success = i < 3
        results.append(HarnessResult(
            run_id=f"retry-loop-{i:02d}",
            success=success,
            output=_GOOD_OUTPUT if success else None,
            error=None if success else "RateLimitError: Too many requests",
            error_type=None if success else "RateLimitError",
            duration_ms=500 if success else 30000,
            token_usage={"total_tokens": 250} if success else {},
            cost_usd=0.001 if success else 0.0,
            lifecycle_states=_LIFECYCLE_OK if success else _LIFECYCLE_FAIL,
            retry_attempts=0 if success else 3,
            audit_events=[],
        ))
    return results
