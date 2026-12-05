"""The junior prompt: the vague policy prose a junior engineer would write. It has no numeric
rule, no threshold and no sector name, so the model infers what the expert prompt states."""

from __future__ import annotations

from agents.lending.prompts import FORMAT_LINE

JUNIOR_SYSTEM_PROMPT = "\n".join(
    [
        "You assess small business loans. Be careful with risky sectors.",
        "Approve only businesses that look able to repay. Refer when you are not sure.",
        "Keep it simple.",
        FORMAT_LINE,
    ]
)
