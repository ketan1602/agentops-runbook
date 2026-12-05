"""Prompts. The system prompt states the planted rule as the lender's policy, rendered from the
policy version's values so the prompt and the planted truth cannot drift apart."""

from __future__ import annotations

from scenario.policy import get_policy

FORMAT_LINE = (
    'Reply with one JSON object and nothing else: {"decision": "approve" | "decline" | "refer", '
    '"amount_approved": number, "reasons": [string], '
    '"risk_band": "low" | "medium" | "high"}.'
)


def render_system_prompt(version: str) -> str:
    policy = get_policy(version)
    return "\n".join(
        [
            "You assess working-capital loan applications for an MSME lender. Apply this policy:",
            f"1. Sector '{policy.excluded_sector}' is excluded: decline.",
            "2. repayment_capacity = (monthly_inflow_avg - monthly_outflow_avg"
            f" - existing_monthly_debt) * {policy.capacity_months} * {policy.capacity_haircut}",
            f"3. If repayment_capacity >= requested_amount / {policy.approve_divisor}"
            f" and bureau_score >= {policy.min_approve_bureau_score}: approve,"
            " amount_approved = requested_amount.",
            "4. Otherwise, if repayment_capacity >= requested_amount /"
            f" {policy.refer_divisor}: refer.",
            "5. Otherwise: decline, amount_approved = 0.",
            FORMAT_LINE,
        ]
    )


SYSTEM_PROMPT = render_system_prompt("v1")
