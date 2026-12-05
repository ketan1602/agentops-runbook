"""Seeded generator for MSME working-capital applications, each with a planted expected decision."""

from __future__ import annotations

import random
from dataclasses import dataclass

from agents.lending.schemas import LoanApplication
from scenario.policy import SECTORS, planted_decision

TARGET_MIX = (("approve", 0.5), ("refer", 0.25), ("decline", 0.25))
MAX_DRAWS = 1000


@dataclass(frozen=True)
class Case:
    application: LoanApplication
    bureau_score: int
    planted: str
    policy_version: str = "v1"
    out_of_scope: bool = False


def generate(n: int, seed: int) -> list[Case]:
    rng = random.Random(f"lending:{seed}")
    names, weights = zip(*TARGET_MIX)
    return [_matching_case(rng, index, seed, rng.choices(names, weights)[0]) for index in range(n)]


def _matching_case(rng: random.Random, index: int, seed: int, target: str) -> Case:
    for _ in range(MAX_DRAWS):
        case = _candidate(rng, index, seed)
        if case.planted == target:
            return case
    raise RuntimeError(f"no application planted as {target!r} in {MAX_DRAWS} draws")


def draw_application(rng: random.Random, index: int, seed: int) -> LoanApplication:
    inflow = round(rng.uniform(50_000, 1_500_000), 2)
    return LoanApplication(
        application_id=f"APP-{seed}-{index:04d}",
        applicant_id=f"APL-{seed}-{index:04d}",
        sector=rng.choice(SECTORS),
        requested_amount=float(round(rng.uniform(200_000, 5_000_000), -3)),
        monthly_inflow_avg=inflow,
        monthly_outflow_avg=round(inflow * rng.uniform(0.4, 1.0), 2),
        existing_monthly_debt=round(inflow * rng.uniform(0.0, 0.3), 2),
        months_of_history=rng.randint(6, 120),
        gst_turnover_annual=round(inflow * 12 * rng.uniform(0.9, 1.3), 2),
    )


def _candidate(rng: random.Random, index: int, seed: int) -> Case:
    app = draw_application(rng, index, seed)
    score = rng.randint(300, 900)
    return Case(application=app, bureau_score=score, planted=planted_decision(app, score))
