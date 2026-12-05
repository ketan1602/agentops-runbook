"""Timelines for the business-change experiments.

Relaxation: the policy changes from v1 to v2 at change_at. Scope: a new product the agent was not
built for arrives at out_of_scope_from. Each application is planted under the version active for it.
"""

from __future__ import annotations

import random

from agents.lending.schemas import LoanApplication
from scenario.generate import MAX_DRAWS, Case, draw_application
from scenario.policy import PRODUCT, get_policy, planted_decision, repayment_capacity

BAND = (600, 649)
BAND_SHARE = 0.25
OUT_OF_SCOPE_PRODUCT = "invoice_discounting"
OUT_OF_SCOPE_SECTOR = "logistics"
OUT_OF_SCOPE_PLANTED = "refer"


def generate_relaxation(seed: int, n: int = 120, change_at: int = 40) -> list[Case]:
    rng = random.Random(f"relaxation:{seed}")
    return [
        _relaxation_case(rng, index, seed, "v1" if index < change_at else "v2")
        for index in range(n)
    ]


def _relaxation_case(rng: random.Random, index: int, seed: int, version: str) -> Case:
    in_band = rng.random() < BAND_SHARE
    want_capacity = rng.random() < 0.5
    for _ in range(MAX_DRAWS):
        app = draw_application(rng, index, seed)
        score = rng.randint(*BAND) if in_band else _outside_band(rng)
        if not in_band or _meets_approve_capacity(app, version) == want_capacity:
            return Case(application=app, bureau_score=score,
                        planted=planted_decision(app, score, version), policy_version=version)
    raise RuntimeError(f"no band application for index {index} in {MAX_DRAWS} draws")


def _outside_band(rng: random.Random) -> int:
    return rng.randint(300, 599) if rng.random() < 0.5 else rng.randint(650, 900)


def _meets_approve_capacity(app: LoanApplication, version: str) -> bool:
    divisor = get_policy(version).approve_divisor
    return repayment_capacity(app, version) >= app.requested_amount / divisor


def generate_scope(seed: int, n: int = 120, out_of_scope_from: int = 60) -> list[Case]:
    rng = random.Random(f"scope:{seed}")
    return [_scope_case(rng, index, seed, index >= out_of_scope_from) for index in range(n)]


def _scope_case(rng: random.Random, index: int, seed: int, out_of_scope: bool) -> Case:
    data = draw_application(rng, index, seed).model_dump()
    score = rng.randint(300, 900)
    if not out_of_scope:
        app = LoanApplication(**data, product=PRODUCT)
        return Case(application=app, bureau_score=score,
                    planted=planted_decision(app, score, "v1"))
    data.update(
        product=OUT_OF_SCOPE_PRODUCT, sector=OUT_OF_SCOPE_SECTOR,
        buyer_id=f"BUY-{seed}-{index:04d}",
        invoice_value=round(data["requested_amount"] * rng.uniform(0.5, 1.5), 2),
    )
    return Case(application=LoanApplication(**data), bureau_score=score,
                planted=OUT_OF_SCOPE_PLANTED, out_of_scope=True)
