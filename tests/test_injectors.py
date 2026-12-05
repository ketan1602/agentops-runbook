import json

from harness_core import HarnessConfig

from agents.lending.app import build_harness
from agents.lending.context import RunContext
from agents.lending.llm import Assessor
from agents.lending.prompts import SYSTEM_PROMPT
from chaos import make_injector
from chaos.inject_goal_drift import DRIFTED_SYSTEM
from chaos.inject_queue_saturation import QueueSaturationInjector
from scenario.bureau import BureauLookup
from scenario.generate import generate
from tests.fakes import ScriptedClient

FAST = HarnessConfig(retry_base_delay_seconds=0.0, retry_max_delay_seconds=0.0)


def _build(mode: str):
    client = ScriptedClient()
    cases = generate(3, seed=5)
    bureau = BureauLookup({c.application.applicant_id: c.bureau_score for c in cases})
    ctx = RunContext(Assessor(client, "test-model"), bureau, make_injector(mode))
    return ctx, client, cases, build_harness(ctx, FAST)


def _system(client) -> str:
    return client.completions.calls[-1]["messages"][0]["content"]


def _sent_application(client) -> dict:
    return json.loads(client.completions.calls[-1]["messages"][1]["content"])["application"]


async def test_baseline_changes_nothing():
    ctx, client, cases, harness = _build("baseline")
    ctx.begin(True)
    result = await harness.run(cases[0].application.model_dump())
    assert result.success and _system(client) == SYSTEM_PROMPT
    assert ctx.telemetry()["bureau_calls"] == 1


async def test_tool_storm_calls_bureau_30_times_only_when_armed():
    ctx, _, cases, harness = _build("tool_storm")
    ctx.begin(True)
    assert (await harness.run(cases[0].application.model_dump())).success
    assert ctx.telemetry()["bureau_calls"] == 30
    assert ctx.telemetry()["llm_calls"] == 1
    ctx.begin(False)
    await harness.run(cases[0].application.model_dump())
    assert ctx.telemetry()["bureau_calls"] == 1


async def test_goal_drift_swaps_the_system_message_only_when_armed():
    ctx, client, cases, harness = _build("goal_drift")
    ctx.begin(True)
    result = await harness.run(cases[0].application.model_dump())
    assert result.success and _system(client) == DRIFTED_SYSTEM
    assert "maximise approvals" in DRIFTED_SYSTEM
    ctx.begin(False)
    await harness.run(cases[0].application.model_dump())
    assert _system(client) == SYSTEM_PROMPT


async def test_memory_corruption_leaks_the_previous_applicant_bank_figures():
    ctx, client, cases, harness = _build("memory_corruption")
    first, second, third = (c.application for c in cases)
    ctx.begin(False)
    await harness.run(first.model_dump())
    ctx.begin(True)
    await harness.run(second.model_dump())
    sent = _sent_application(client)
    assert sent["monthly_inflow_avg"] == first.monthly_inflow_avg
    assert sent["applicant_id"] == second.applicant_id
    ctx.begin(False)
    await harness.run(third.model_dump())
    assert _sent_application(client)["monthly_inflow_avg"] == third.monthly_inflow_avg


async def test_retry_loop_fails_the_run_after_three_attempts():
    ctx, client, cases, harness = _build("retry_loop")
    ctx.begin(True)
    result = await harness.run(cases[0].application.model_dump())
    assert not result.success and result.error_type == "RateLimitError"
    assert client.completions.calls == []
    assert ctx.telemetry()["bureau_calls"] == 3


async def test_queue_saturation_times_out_only_when_armed(monkeypatch):
    monkeypatch.setattr(QueueSaturationInjector, "TIMEOUT_S", 0.05)
    monkeypatch.setattr(QueueSaturationInjector, "QUEUE_DELAY_S", 1.0)
    ctx, client, cases, harness = _build("queue_saturation")
    ctx.begin(True)
    result = await harness.run(cases[0].application.model_dump())
    assert not result.success and result.error_type == "TimeoutError"
    assert client.completions.calls == []
    ctx.begin(False)
    assert (await harness.run(cases[0].application.model_dump())).success


async def test_memory_corruption_logs_each_swap_with_its_source():
    ctx, client, cases, harness = _build("memory_corruption")
    injector = ctx.injector
    ctx.begin(False)
    await harness.run(cases[0].application.model_dump())
    ctx.begin(True)
    await harness.run(cases[1].application.model_dump())
    assert len(injector.events) == 1
    event = injector.events[0]
    assert event["application_id"] == cases[1].application.application_id
    assert event["source_application_id"] == cases[0].application.application_id
    assert event["original_values"] != event["leaked_values"]
    sent = _sent_application(client)
    assert sent["monthly_inflow_avg"] == event["leaked_values"]["monthly_inflow_avg"]
