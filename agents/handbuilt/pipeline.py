"""Hand-built arm: one bureau pull, one model call, json.loads, return. No retries, timeouts,
validation or policy check. It shares the prompt text and the injector hooks with the harness
arm, so the difference between the arms is enforcement, not knowledge or wiring."""

from __future__ import annotations

import json

from agents.lending.context import RunContext
from agents.lending.llm import build_messages
from agents.lending.prompts import SYSTEM_PROMPT


async def assess_application(
    ctx: RunContext, application: dict, system: str = SYSTEM_PROMPT
) -> dict:
    record: dict = {}
    for _ in range(ctx.injector.bureau_repeats(ctx.armed)):
        record = ctx.bureau(application["applicant_id"])
    record = ctx.injector.bureau_record(ctx.armed, record)
    applicant = dict(application)
    system, applicant = ctx.injector.prompt(ctx.armed, system, applicant)
    messages = build_messages(system, applicant, record)
    reply = await ctx.injector.invoke(ctx.armed, lambda: ctx.assessor.complete(messages))
    return json.loads(reply)
