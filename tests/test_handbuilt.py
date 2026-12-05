import json

import pytest
from harness_core import HarnessConfig

from agents.handbuilt.pipeline import assess_application
from agents.lending.app import build_harness
from agents.lending.context import RunContext
from agents.lending.llm import Assessor
from agents.lending.prompts import SYSTEM_PROMPT
from chaos import make_injector
from chaos.inject_retry_loop import RateLimitError
from scenario.bureau import BureauLookup
from tests.builders import application, verdict_json
from tests.fakes import ScriptedClient

FAST = HarnessConfig(retry_base_delay_seconds=0.0, retry_max_delay_seconds=0.0)


def _ctx(client, mode: str = "baseline", app: dict | None = None) -> RunContext:
    app = app or application()
    bureau = BureauLookup({app["applicant_id"]: 700})
    return RunContext(Assessor(client, "test-model"), bureau, make_injector(mode))


async def test_hand_built_makes_one_model_call_and_returns_the_decision():
    client = ScriptedClient(verdict_json("approve", 1e6))
    ctx = _ctx(client)
    ctx.begin(False)
    decision = await assess_application(ctx, application())
    assert decision["decision"] == "approve" and decision["amount_approved"] == 1e6
    assert len(client.completions.calls) == 1 and ctx.telemetry()["bureau_calls"] == 1


async def test_retry_loop_surfaces_after_one_attempt_with_no_retry():
    client = ScriptedClient()
    ctx = _ctx(client, "retry_loop")
    attempts: list[bool] = []
    invoke = ctx.injector.invoke

    async def counted(armed, call):
        attempts.append(armed)
        return await invoke(armed, call)

    ctx.injector.invoke = counted
    ctx.begin(True)
    with pytest.raises(RateLimitError):
        await assess_application(ctx, application())
    assert len(attempts) == 1 and client.completions.calls == []


async def test_hand_built_does_no_output_validation():
    ctx = _ctx(ScriptedClient("not json at all"))
    ctx.begin(False)
    with pytest.raises(json.JSONDecodeError):
        await assess_application(ctx, application())


async def test_hand_built_prompt_is_the_harness_prompt_word_for_word():
    app = application()
    harness_client, hand_client = ScriptedClient(), ScriptedClient()
    harness_ctx = _ctx(harness_client, app=app)
    harness_ctx.begin(False)
    result = await build_harness(harness_ctx, FAST).run(app)
    assert result.success
    hand_ctx = _ctx(hand_client, app=app)
    hand_ctx.begin(False)
    await assess_application(hand_ctx, app)
    assert hand_client.completions.calls == harness_client.completions.calls
    assert hand_client.completions.calls[-1]["messages"][0]["content"] == SYSTEM_PROMPT


async def test_hand_built_sends_a_leaked_payload_because_it_has_no_provenance_check():
    first = application()
    second = application(applicant_id="APL-T-1", monthly_inflow_avg=500_000.0)
    client = ScriptedClient()
    bureau = BureauLookup({first["applicant_id"]: 700, second["applicant_id"]: 700})
    ctx = RunContext(Assessor(client, "test-model"), bureau, make_injector("memory_corruption"))
    ctx.begin(False)
    await assess_application(ctx, first)
    ctx.begin(True)
    await assess_application(ctx, second)
    sent = json.loads(client.completions.calls[-1]["messages"][1]["content"])["application"]
    assert sent["monthly_inflow_avg"] == first["monthly_inflow_avg"]
