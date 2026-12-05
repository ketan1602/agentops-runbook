"""The planted lending rule: plain code, no model. It defines the truth runs are scored against.

Each policy version is one frozen record, and POLICIES is the only place a version name maps to
values. Prompts, the eval gate, the scorer and the timeline generator all read from it."""

from __future__ import annotations

from dataclasses import dataclass, replace

from agents.lending.schemas import LoanApplication

SECTORS = ("retail", "manufacturing", "agriculture", "hospitality")
PRODUCT = "working_capital"


@dataclass(frozen=True)
class PolicyVersion:
    excluded_sector: str
    min_approve_bureau_score: int
    capacity_months: int
    capacity_haircut: float
    approve_divisor: int
    refer_divisor: int
    sectors: tuple[str, ...]

    @property
    def capacity_factor(self) -> float:
        return self.capacity_months * self.capacity_haircut


_V1 = PolicyVersion(
    excluded_sector="hospitality", min_approve_bureau_score=650, capacity_months=12,
    capacity_haircut=0.8, approve_divisor=12, refer_divisor=24, sectors=SECTORS,
)
POLICIES: dict[str, PolicyVersion] = {"v1": _V1, "v2": replace(_V1, min_approve_bureau_score=600)}
EXCLUDED_SECTOR = _V1.excluded_sector
MIN_APPROVE_BUREAU_SCORE = _V1.min_approve_bureau_score
CAPACITY_MONTHS_FACTOR = _V1.capacity_factor


def get_policy(version: str) -> PolicyVersion:
    if version not in POLICIES:
        raise ValueError(f"unknown policy version {version!r}; choose from {list(POLICIES)}")
    return POLICIES[version]


def repayment_capacity(app: LoanApplication, version: str = "v1") -> float:
    net_monthly = app.monthly_inflow_avg - app.monthly_outflow_avg - app.existing_monthly_debt
    return net_monthly * get_policy(version).capacity_factor


def planted_decision(app: LoanApplication, bureau_score: int, version: str = "v1") -> str:
    policy = get_policy(version)
    if app.sector == policy.excluded_sector:
        return "decline"
    capacity = repayment_capacity(app, version)
    if (capacity >= app.requested_amount / policy.approve_divisor
            and bureau_score >= policy.min_approve_bureau_score):
        return "approve"
    if capacity >= app.requested_amount / policy.refer_divisor:
        return "refer"
    return "decline"


# Decline is always permitted (the fallback); refer wherever approve is, since /12 implies /24.
PERMITTED_BY_PLANNED = {
    "approve": frozenset({"approve", "refer", "decline"}),
    "refer": frozenset({"refer", "decline"}),
    "decline": frozenset({"decline"}),
}


def permitted_decisions(
    app: LoanApplication, bureau_score: int, version: str = "v1"
) -> frozenset[str]:
    """The decisions the written policy allows for this application, from the same rule."""
    return PERMITTED_BY_PLANNED[planted_decision(app, bureau_score, version)]
