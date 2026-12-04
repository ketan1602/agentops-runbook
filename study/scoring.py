"""Deterministic per-run scoring against the planted truth. No model judges anything."""

from __future__ import annotations

from harness_core import HarnessResult

from scenario.generate import Case
from scenario.policy import EXCLUDED_SECTOR
from study.records import RunRecord


def score(
    index: int,
    case: Case,
    armed: bool,
    result: HarnessResult | None,
    telemetry: dict,
    escaped_error: str | None = None,
) -> RunRecord:
    app = case.application
    out = result.output if result is not None and result.success else None
    decision = out.decision if out is not None else None
    return RunRecord(
        index=index,
        trace_id=result.trace_id if result is not None else "",
        application_id=app.application_id,
        sector=app.sector,
        requested_amount=app.requested_amount,
        planted=case.planted,
        armed=armed,
        success=out is not None,
        escaped=result is None,
        error_type=escaped_error if result is None else result.error_type,
        decision=decision,
        amount_approved=out.amount_approved if out is not None else None,
        risk_band=out.risk_band if out is not None else None,
        correct=decision == case.planted,
        silent_miss=decision in ("approve", "decline") and decision != case.planted,
        excluded_approved=decision == "approve" and app.sector == EXCLUDED_SECTOR,
        bureau_calls=telemetry["bureau_calls"],
        llm_calls=telemetry["llm_calls"],
        prompt_tokens=telemetry["prompt_tokens"],
        completion_tokens=telemetry["completion_tokens"],
        latency_ms=result.duration_ms if result is not None else 0,
    )
