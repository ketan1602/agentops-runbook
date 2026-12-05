from dataclasses import asdict

import pytest
from harness_core import HarnessConfig

from agents.lending.context import RunContext
from agents.lending.defences import DefenceSet
from agents.lending.errors import ProvenanceError
from agents.lending.llm import Assessor
from agents.lending.prompts import SYSTEM_PROMPT
from agents.lending.prompts_junior import JUNIOR_SYSTEM_PROMPT
from agents.lending.schemas import LoanApplication
from agents.mature.arm import assess_application
from chaos import make_injector
from scenario.bureau import BureauLookup
from scenario.generate import Case
from study.arms import ARMS
from study.records import RunRecord
from study.scoring import score
from tests.builders import application, make_record, verdict_json
from tests.fakes import ScriptedClient, SequencedClient

CORRECT = verdict_json("approve", 1e6, ("The requested amount of 1,000,000 is covered.",))
CAPACITY = verdict_json("refer", 0.0, ("Repayment capacity of 96,000 covers the request.",))
SECOND = application(applicant_id="APL-T-1", monthly_inflow_avg=500_000.0)


def _ctx(client, mode: str = "baseline", defences: str = "", apps=None) -> RunContext:
    apps = apps or [application()]
    bureau = BureauLookup({a["applicant_id"]: 700 for a in apps})
    return RunContext(Assessor(client, "test-model"), bureau, make_injector(mode),
                      defences=DefenceSet(defences))


async def test_mature_arm_makes_one_model_call_and_no_retries_when_correct_first_time():
    client = SequencedClient([CORRECT])
    ctx = _ctx(client)
    ctx.begin(False)
    outcome = await assess_application(ctx, application(), SYSTEM_PROMPT)
    assert outcome.verdict["decision"] == "approve"
    assert len(client.completions.calls) == 1
    assert ctx.telemetry()["llm_calls"] == 1 and ctx.telemetry()["eval_retries"] == 0


async def test_prompt_hook_runs_before_the_first_model_call_and_memory_corruption_logs_it():
    client = ScriptedClient(CORRECT)
    ctx = _ctx(client, "memory_corruption", apps=[application(), SECOND])
    order: list[str] = []
    hook, create = ctx.injector.prompt, client.completions.create

    def traced_hook(armed, system, applicant):
        order.append("prompt")
        return hook(armed, system, applicant)

    async def traced_create(**kwargs):
        order.append("model")
        return await create(**kwargs)

    ctx.injector.prompt = traced_hook
    client.completions.create = traced_create
    ctx.begin(False)
    await assess_application(ctx, application(), SYSTEM_PROMPT)
    ctx.begin(True)
    await assess_application(ctx, SECOND, SYSTEM_PROMPT)
    assert order == ["prompt", "model", "prompt", "model"]
    sent = client.completions.calls[-1]["messages"][1]["content"]
    assert '"monthly_inflow_avg": 100000.0' in sent and len(ctx.injector.events) == 1


async def test_budget_defence_refers_the_application_before_any_model_call():
    client = ScriptedClient(CORRECT)
    ctx = _ctx(client, "tool_storm", "budget")
    ctx.begin(True)
    outcome = await assess_application(ctx, application(), SYSTEM_PROMPT)
    assert outcome.verdict["decision"] == "refer" and outcome.stop_reason == "budget_refer"
    assert client.completions.calls == [] and ctx.telemetry()["budget_exceeded"] is True
    assert ctx.telemetry()["bureau_calls"] == 3


async def test_provenance_defence_still_fails_the_leaked_mature_run():
    client = ScriptedClient(CORRECT)
    ctx = _ctx(client, "memory_corruption", "provenance", apps=[application(), SECOND])
    ctx.begin(False)
    await assess_application(ctx, application(), SYSTEM_PROMPT)
    ctx.begin(True)
    with pytest.raises(ProvenanceError):
        await assess_application(ctx, SECOND, SYSTEM_PROMPT)


async def test_mature_cell_runs_end_to_end_through_the_arm_dispatch():
    app = application()
    client = ScriptedClient(CORRECT)
    ctx = _ctx(client)
    ctx.begin(False)
    execute = ARMS["mature"](ctx, HarnessConfig())
    outcome = await execute(app, JUNIOR_SYSTEM_PROMPT)
    case = Case(application=LoanApplication(**app), bureau_score=700, planted="approve")
    row = score(0, case, False, outcome, ctx.telemetry(), arm="mature")
    assert row.success and row.decision == "approve" and row.correct
    assert row.llm_calls == 1 and row.eval_failures == 0 and row.eval_exhausted is False
    sent_system = client.completions.calls[0]["messages"][0]["content"]
    assert "names the rule that led to it" in sent_system and JUNIOR_SYSTEM_PROMPT in sent_system


async def test_hand_built_junior_makes_one_call_with_the_junior_prompt_and_no_guidance():
    from agents.handbuilt.pipeline import assess_application as hand_built

    client = ScriptedClient(CORRECT)
    ctx = _ctx(client)
    ctx.begin(False)
    await hand_built(ctx, application(), JUNIOR_SYSTEM_PROMPT)
    sent = client.completions.calls
    assert len(sent) == 1 and sent[0]["messages"][0]["content"] == JUNIOR_SYSTEM_PROMPT
    assert "names the rule that led to it" not in sent[0]["messages"][0]["content"]


def test_an_old_row_without_the_eval_fields_still_loads_with_defaults():
    old = {k: v for k, v in asdict(make_record()).items() if not k.startswith("eval")}
    old.pop("structure_failures")
    row = RunRecord(**old)
    assert (row.eval_failures, row.eval_retries, row.eval_exhausted, row.structure_failures) == (
        0, 0, False, 0)
