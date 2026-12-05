"""Harness I/O contracts. LendingDecision is deliberately lenient: the SLO monitor, not
pydantic, judges whether a decision is in policy, so out-of-policy output is measured."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class LoanApplication(BaseModel):
    model_config = ConfigDict(extra="allow")

    application_id: str
    applicant_id: str
    sector: str
    requested_amount: float = Field(gt=0)
    monthly_inflow_avg: float
    monthly_outflow_avg: float
    existing_monthly_debt: float
    months_of_history: int = Field(ge=0)
    gst_turnover_annual: float


class LendingDecision(BaseModel):
    decision: str
    amount_approved: float
    reasons: list[str]
    risk_band: str
