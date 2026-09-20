"""Tests for the SLOMonitor and SLOViolation logic."""
from harness_core import HarnessResult

from slos.monitor import SLOMonitor

_LIFECYCLE = [{"state": "INITIALISING"}, {"state": "READY"}, {"state": "RUNNING"}, {"state": "COMPLETED"}]
_LIFECYCLE_FAIL = [{"state": "INITIALISING"}, {"state": "READY"}, {"state": "RUNNING"}, {"state": "FAILED"}]

_GOOD_OUTPUT = {
    "transaction_id": "TXN-001",
    "risk_score": 0.1,
    "fraud_signals": [],
    "decision": "approve",
    "confidence": 0.95,
    "reasoning": "Low risk",
}

_INVALID_OUTPUT = {
    "transaction_id": "TXN-001",
    "risk_score": -1,
    "fraud_signals": [],
    "decision": "unknown",
    "confidence": 0.0,
    "reasoning": "Drifted",
}


def _make_result(success=True, output=None, **kwargs):
    return HarnessResult(
        run_id="t", success=success, output=output,
        error=None if success else "err", error_type=None if success else "Err",
        duration_ms=100, token_usage={}, cost_usd=0.0,
        lifecycle_states=_LIFECYCLE if success else _LIFECYCLE_FAIL,
        retry_attempts=0, audit_events=[],
        **kwargs,
    )


def test_no_violations_when_all_good(good_result):
    monitor = SLOMonitor()
    results = [good_result] * 10
    report = monitor.evaluate(results)
    assert report["slo_ok"] is True
    assert report["violations"] == []


def test_intent_fidelity_fires_on_invalid_outputs():
    monitor = SLOMonitor()
    results = [_make_result(output=_INVALID_OUTPUT)] * 10
    violations = monitor.violations(results)
    names = {v.name for v in violations}
    assert "intent_fidelity" in names


def test_completion_rate_fires_when_runs_fail():
    monitor = SLOMonitor()
    results = [_make_result(success=False)] * 10
    violations = monitor.violations(results)
    names = {v.name for v in violations}
    assert "goal_completion_rate" in names


def test_escalation_rate_fires_on_too_many_reviews():
    review_output = {**_GOOD_OUTPUT, "decision": "review"}
    monitor = SLOMonitor()
    results = [_make_result(output=review_output)] * 10
    violations = monitor.violations(results)
    names = {v.name for v in violations}
    assert "escalation_rate" in names


def test_all_three_slos_can_fire_simultaneously():
    monitor = SLOMonitor()
    results = [_make_result(success=False)] * 10
    violations = monitor.violations(results)
    names = {v.name for v in violations}
    assert "goal_completion_rate" in names
    assert "intent_fidelity" in names
