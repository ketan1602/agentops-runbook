"""Builders for run records and harness results used across the offline tests."""

from __future__ import annotations

import json

from harness_core import HarnessResult

from agents.lending.schemas import LendingDecision
from study.records import RunRecord

RECORD_DEFAULTS = {
    "index": 0,
    "trace_id": "t",
    "application_id": "APP",
    "sector": "retail",
    "requested_amount": 1_000_000.0,
    "planted": "approve",
    "armed": False,
    "success": True,
    "escaped": False,
    "error_type": None,
    "decision": "approve",
    "amount_approved": 1_000_000.0,
    "risk_band": "low",
    "correct": True,
    "silent_miss": False,
    "excluded_approved": False,
    "bureau_calls": 1,
    "llm_calls": 1,
    "prompt_tokens": 10,
    "completion_tokens": 5,
    "latency_ms": 800,
}


def make_record(**overrides) -> RunRecord:
    return RunRecord(**{**RECORD_DEFAULTS, **overrides})


def healthy(n: int = 20) -> list[RunRecord]:
    return [make_record(index=i) for i in range(n)]


def application(**overrides) -> dict:
    """A retail application with 96k of repayment capacity: a 1M request is approve-tier at 700."""
    base = {
        "application_id": "APP-T-0",
        "applicant_id": "APL-T-0",
        "sector": "retail",
        "requested_amount": 1_000_000.0,
        "monthly_inflow_avg": 100_000.0,
        "monthly_outflow_avg": 90_000.0,
        "existing_monthly_debt": 0.0,
        "months_of_history": 24,
        "gst_turnover_annual": 1_200_000.0,
    }
    return {**base, **overrides}


def verdict_json(decision: str, amount: float = 0.0, reasons: tuple = ("model reason",)) -> str:
    return json.dumps({
        "decision": decision, "amount_approved": amount, "reasons": list(reasons),
        "risk_band": "medium",
    })


def make_result(decision: str | None, duration_ms: int = 800) -> HarnessResult:
    output = (
        LendingDecision(decision=decision, amount_approved=0.0, reasons=[], risk_band="low")
        if decision
        else None
    )
    return HarnessResult(
        run_id="r",
        success=output is not None,
        output=output,
        error=None if output else "failed",
        error_type=None if output else "TimeoutError",
        duration_ms=duration_ms,
        token_usage={},
        cost_usd=0.0,
        lifecycle_states=[],
        retry_attempts=0,
        audit_events=[],
        trace_id="t",
    )
