"""Graph state: the flat application fields the harness passes in, plus what the nodes add."""

from __future__ import annotations

from typing import TypedDict


class LendingState(TypedDict, total=False):
    application_id: str
    applicant_id: str
    sector: str
    requested_amount: float
    monthly_inflow_avg: float
    monthly_outflow_avg: float
    existing_monthly_debt: float
    months_of_history: int
    gst_turnover_annual: float
    bureau: dict
    decision: str
    amount_approved: float
    reasons: list[str]
    risk_band: str
