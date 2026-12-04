"""One row per application: the unit that scoring, the SLO monitor and the summary all read."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RunRecord:
    index: int
    trace_id: str
    application_id: str
    sector: str
    requested_amount: float
    planted: str
    armed: bool
    success: bool
    escaped: bool
    error_type: str | None
    decision: str | None
    amount_approved: float | None
    risk_band: str | None
    correct: bool
    silent_miss: bool
    excluded_approved: bool
    bureau_calls: int
    llm_calls: int
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
