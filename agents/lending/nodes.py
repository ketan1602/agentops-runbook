"""Graph nodes. Each closes over the RunContext so the same code serves clean and armed runs."""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable

from agents.lending.context import RunContext
from agents.lending.llm import parse_verdict
from agents.lending.prompts import SYSTEM_PROMPT
from agents.lending.schemas import LoanApplication


def pull_bureau_node(ctx: RunContext) -> Callable[[dict], Awaitable[dict]]:
    async def pull_bureau(state: dict) -> dict:
        record: dict = {}
        for _ in range(ctx.injector.bureau_repeats(ctx.armed)):
            record = ctx.bureau(state["applicant_id"])
        return {"bureau": record}

    return pull_bureau


def assess_node(ctx: RunContext) -> Callable[[dict], Awaitable[dict]]:
    async def assess(state: dict) -> dict:
        applicant = {key: state[key] for key in LoanApplication.model_fields}
        system, applicant = ctx.injector.prompt(ctx.armed, SYSTEM_PROMPT, applicant)
        messages = [
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": json.dumps({"application": applicant, "bureau": state["bureau"]}),
            },
        ]
        reply = await ctx.injector.invoke(ctx.armed, lambda: ctx.assessor.complete(messages))
        return parse_verdict(reply)

    return assess
