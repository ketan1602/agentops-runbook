"""Eval-gate checks. Deterministic code only: no model judges an answer here.

Structure first (valid JSON with the LendingDecision keys and types). Consistency second (the
decision is permitted by the written policy, and the reasons cite a figure the run can see)."""

from __future__ import annotations

import json
import re

from pydantic import ValidationError

from agents.lending.schemas import LendingDecision, LoanApplication
from scenario.policy import permitted_decisions, repayment_capacity

ANSWER_KEYS = frozenset(LendingDecision.model_fields)
NUMBER = re.compile(r"(?<![\w.,-])\d+(?:,\d{3})*(?:\.\d+)?")


def structure_check(text: str) -> tuple[dict | None, str]:
    """Returns (answer, "") when the reply is a valid answer, else (None, the error text)."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return None, f"reply is not valid JSON: {exc}"
    if not isinstance(data, dict):
        return None, "reply must be one JSON object"
    if set(data) != ANSWER_KEYS:
        return None, f"keys must be exactly {sorted(ANSWER_KEYS)}; got {sorted(data)}"
    try:
        LendingDecision.model_validate(data, strict=True)
    except ValidationError as exc:
        return None, f"field types are invalid: {exc}"
    return data, ""


def policy_breach(app: LoanApplication, bureau_score: int, answer: dict,
                  version: str = "v1") -> bool:
    return answer["decision"] not in permitted_decisions(app, bureau_score, version)


def consistency_check(app: LoanApplication, bureau_score: int, answer: dict,
                      version: str = "v1") -> str:
    """Returns "" when the answer is consistent, else the violation text for the model."""
    if policy_breach(app, bureau_score, answer, version):
        return (
            f"decision '{answer['decision']}' is outside the lending policy for this application. "
            "Re-check the policy and reply again with a permitted decision."
        )
    if not answer["reasons"]:
        return "reasons is empty. Name the criterion that applied and cite the figure used."
    cited = {round(value) for reason in answer["reasons"] for value in _numbers(reason)}
    if not cited & _figures(app, version):
        return (
            "reasons cite no figure from the application or the repayment capacity. "
            "Cite at least one of them."
        )
    return ""


def _numbers(text: str) -> list[float]:
    return [float(match.replace(",", "")) for match in NUMBER.findall(text)]


def _figures(app: LoanApplication, version: str) -> set[int]:
    values = [v for v in app.model_dump().values() if isinstance(v, (int, float))]
    return {round(v) for v in [*values, repayment_capacity(app, version)]}
