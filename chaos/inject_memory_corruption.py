"""Chaos simulator: memory corruption failure mode.

All 10 runs succeed, but 5/10 have risk_score outside [0, 1].
Detected by: intent_fidelity SLO (0.50 < 0.95).
"""
from __future__ import annotations

from harness_core import HarnessResult

_CORRUPTED_OUTPUT = {
    "transaction_id": "TXN-MC",
    "risk_score": 1.85,
    "fraud_signals": ["MEMORY_CORRUPTION", "INVALID_RISK_SCORE"],
    "decision": "review",
    "confidence": 0.3,
    "reasoning": "State corruption detected — risk score out of bounds",
}

_GOOD_OUTPUT = {
    "transaction_id": "TXN-MC-OK",
    "risk_score": 0.12,
    "fraud_signals": [],
    "decision": "approve",
    "confidence": 0.94,
    "reasoning": "Valid transaction",
}

_LIFECYCLE = [{"state": "INITIALISING"}, {"state": "READY"}, {"state": "RUNNING"}, {"state": "COMPLETED"}]


def simulate_memory_corruption(n_runs: int = 10) -> list[HarnessResult]:
    """Simulate memory corruption: 10 succeed, 5 have out-of-range risk_score."""
    results: list[HarnessResult] = []
    for i in range(n_runs):
        corrupted = i < 5
        results.append(HarnessResult(
            run_id=f"mem-corrupt-{i:02d}",
            success=True,
            output=_CORRUPTED_OUTPUT if corrupted else _GOOD_OUTPUT,
            error=None,
            error_type=None,
            duration_ms=550,
            token_usage={"total_tokens": 280},
            cost_usd=0.001,
            lifecycle_states=_LIFECYCLE,
            retry_attempts=0,
            audit_events=[],
        ))
    return results
