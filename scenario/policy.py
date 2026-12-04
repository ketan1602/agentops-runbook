"""The planted lending rule: plain code, no model. It defines the truth runs are scored against."""

from __future__ import annotations

from agents.lending.schemas import LoanApplication

SECTORS = ("retail", "manufacturing", "agriculture", "hospitality")
EXCLUDED_SECTOR = "hospitality"
MIN_APPROVE_BUREAU_SCORE = 650
CAPACITY_MONTHS_FACTOR = 12 * 0.8


def repayment_capacity(app: LoanApplication) -> float:
    net_monthly = app.monthly_inflow_avg - app.monthly_outflow_avg - app.existing_monthly_debt
    return net_monthly * CAPACITY_MONTHS_FACTOR


def planted_decision(app: LoanApplication, bureau_score: int) -> str:
    if app.sector == EXCLUDED_SECTOR:
        return "decline"
    capacity = repayment_capacity(app)
    if capacity >= app.requested_amount / 12 and bureau_score >= MIN_APPROVE_BUREAU_SCORE:
        return "approve"
    if capacity >= app.requested_amount / 24:
        return "refer"
    return "decline"
