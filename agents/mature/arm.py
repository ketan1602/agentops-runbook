"""One application through the mature arm.

The bureau pull and the prompt hook run outside the model loop, in the same order as the lending
graph. The kernel loop then manages the model answer, and the eval gate checks each attempt to
finish. The loop manages the answer only, not the bureau pull."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

from harness_core.kernel.approvals import InMemoryApprovals
from harness_core.kernel.loop import Limits, StuckDetector, build_loop
from harness_core.kernel.loop.result import VERIFY_FAILED
from harness_core.kernel.tools import ToolRegistry
from harness_core.kernel.trace.memory import InMemoryTelemetry

from agents.lending.context import RunContext
from agents.lending.errors import ToolBudgetExceeded
from agents.lending.llm import build_messages
from agents.lending.schemas import LoanApplication
from agents.mature.bridge import ModelBridge
from agents.mature.gate import EVAL_RETRIES, AnswerSandbox, build_gate

LIMITS = Limits(max_steps=30, max_cost=5.0, max_wall_seconds=900.0, max_tokens=1_000_000)
BUDGET_REFER = {
    "decision": "refer", "amount_approved": 0.0,
    "reasons": ["Bureau call budget exceeded: referred to a person before a decision."],
    "risk_band": "medium",
}


@dataclass(frozen=True)
class MatureOutcome:
    verdict: dict | None
    stop_reason: str


async def assess_application(ctx: RunContext, application: dict, system: str) -> MatureOutcome:
    scoped = ctx.defences.before_assess(ctx, application)
    if scoped is not None:
        return MatureOutcome(scoped, "scope_refer")
    record: dict = {}
    try:
        for _ in range(ctx.injector.bureau_repeats(ctx.armed)):
            ctx.defences.before_bureau(ctx)
            record = ctx.bureau(application["applicant_id"])
    except ToolBudgetExceeded:
        return MatureOutcome(dict(BUDGET_REFER), "budget_refer")
    record = ctx.injector.bureau_record(ctx.armed, record)
    authoritative = {key: application[key] for key in LoanApplication.model_fields}
    system, applicant = ctx.injector.prompt(ctx.armed, system, dict(authoritative))
    ctx.defences.before_model(ctx, applicant, authoritative)
    system_msg, task = (m["content"] for m in build_messages(system, applicant, record))

    async def call(wire: list[dict]) -> str:
        return await ctx.injector.invoke(ctx.armed, lambda: ctx.assessor.complete(wire))

    bridge = ModelBridge(system_msg, call, asyncio.get_running_loop())
    sandbox = AnswerSandbox(lambda: bridge.last_content, LoanApplication(**authoritative),
                            record["bureau_score"], ctx.policy_version)
    loop = build_loop(
        bridge, ToolRegistry(), InMemoryTelemetry(), approvals=InMemoryApprovals(),
        limits=LIMITS, stuck=StuckDetector(), verify=build_gate(sandbox),
    )  # fmt: skip
    result = await asyncio.to_thread(loop.run, task)
    _record_eval(ctx, sandbox, result.status == VERIFY_FAILED)
    if sandbox.answer is None:
        return MatureOutcome(None, result.stop_reason)
    verdict = ctx.defences.after_model(ctx, sandbox.answer, authoritative, record)
    return MatureOutcome(verdict, result.stop_reason)


def _record_eval(ctx: RunContext, sandbox: AnswerSandbox, exhausted: bool) -> None:
    ctx.structure_failures = sandbox.structure_failures
    ctx.eval_failures = sandbox.eval_failures
    ctx.eval_retries = min(sandbox.eval_failures, EVAL_RETRIES)
    ctx.eval_exhausted = exhausted
    ctx.policy_breaches = sandbox.policy_breaches
