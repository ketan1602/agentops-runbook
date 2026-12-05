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
    arm: str = "harness"
    defences: str = ""
    policy_overrides: int = 0
    provenance_violation: bool = False
    budget_exceeded: bool = False
    escalated_safely: bool = False
    policy_breaches: int = 0
    eval_failures: int = 0
    eval_retries: int = 0
    eval_exhausted: bool = False
    structure_failures: int = 0
    scope_refers: bool = False
    out_of_scope: bool = False
    policy_version: str = "v1"
