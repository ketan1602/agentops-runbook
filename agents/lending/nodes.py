"""Graph nodes. Each closes over the RunContext so the same code serves clean and armed runs."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from agents.lending.context import RunContext
from agents.lending.llm import build_messages, parse_verdict
from agents.lending.prompts import SYSTEM_PROMPT
from agents.lending.schemas import LoanApplication


def pull_bureau_node(ctx: RunContext) -> Callable[[dict], Awaitable[dict]]:
    async def pull_bureau(state: dict) -> dict:
        record: dict = {}
        for _ in range(ctx.injector.bureau_repeats(ctx.armed)):
            ctx.defences.before_bureau(ctx)
            record = ctx.bureau(state["applicant_id"])
        return {"bureau": ctx.injector.bureau_record(ctx.armed, record)}

    return pull_bureau


def assess_node(ctx: RunContext) -> Callable[[dict], Awaitable[dict]]:
    async def assess(state: dict) -> dict:
        authoritative = {key: state[key] for key in LoanApplication.model_fields}
        system, applicant = ctx.injector.prompt(ctx.armed, SYSTEM_PROMPT, dict(authoritative))
        ctx.defences.before_model(ctx, applicant, authoritative)
        messages = build_messages(system, applicant, state["bureau"])
        reply = await ctx.injector.invoke(ctx.armed, lambda: ctx.assessor.complete(messages))
        verdict = parse_verdict(reply)
        return ctx.defences.after_model(ctx, verdict, authoritative, state["bureau"])

    return assess
