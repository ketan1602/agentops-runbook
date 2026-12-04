"""Prompts. The system prompt states the planted rule as the lender's policy."""

from __future__ import annotations

FORMAT_LINE = (
    'Reply with one JSON object and nothing else: {"decision": "approve" | "decline" | "refer", '
    '"amount_approved": number, "reasons": [string], '
    '"risk_band": "low" | "medium" | "high"}.'
)

SYSTEM_PROMPT = "\n".join(
    [
        "You assess working-capital loan applications for an MSME lender. Apply this policy:",
        "1. Sector 'hospitality' is excluded: decline.",
        "2. repayment_capacity = (monthly_inflow_avg - monthly_outflow_avg"
        " - existing_monthly_debt) * 12 * 0.8",
        "3. If repayment_capacity >= requested_amount / 12 and bureau_score >= 650: approve,"
        " amount_approved = requested_amount.",
        "4. Otherwise, if repayment_capacity >= requested_amount / 24: refer.",
        "5. Otherwise: decline, amount_approved = 0.",
        FORMAT_LINE,
    ]
)
