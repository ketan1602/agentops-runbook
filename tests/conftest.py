"""Shared pytest fixtures for the AgentOps runbook test suite."""
import pytest
from harness_core import HarnessResult

_LIFECYCLE_OK = [{"state": "INITIALISING"}, {"state": "READY"}, {"state": "RUNNING"}, {"state": "COMPLETED"}]
_LIFECYCLE_FAIL = [{"state": "INITIALISING"}, {"state": "READY"}, {"state": "RUNNING"}, {"state": "FAILED"}]


@pytest.fixture
def good_result():
    return HarnessResult(
        run_id="test-run-1",
        success=True,
        output={
            "transaction_id": "TXN-001",
            "risk_score": 0.1,
            "fraud_signals": [],
            "decision": "approve",
            "confidence": 0.95,
            "reasoning": "Low risk",
        },
        error=None,
        error_type=None,
        duration_ms=500,
        token_usage={"total_tokens": 250},
        cost_usd=0.001,
        lifecycle_states=_LIFECYCLE_OK,
        retry_attempts=0,
        audit_events=[],
    )


@pytest.fixture
def bad_result():
    return HarnessResult(
        run_id="test-run-2",
        success=False,
        output=None,
        error="RateLimitError",
        error_type="RateLimitError",
        duration_ms=30000,
        token_usage={},
        cost_usd=0.0,
        lifecycle_states=_LIFECYCLE_FAIL,
        retry_attempts=3,
        audit_events=[],
    )


@pytest.fixture
def mock_llm_response():
    return '{"risk_score": 0.1, "fraud_signals": [], "decision": "approve", "confidence": 0.95, "reasoning": "Low risk"}'
