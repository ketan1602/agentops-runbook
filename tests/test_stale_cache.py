import json

from harness_core import HarnessConfig

from agents.lending.app import build_harness
from agents.lending.context import RunContext
from agents.lending.defences import DefenceSet
from agents.lending.llm import Assessor
from chaos import EVAL_ONLY_MODES, MODES, make_injector
from chaos.inject_stale_cache import StaleCacheInjector
from scenario.bureau import BureauLookup
from tests.builders import application, verdict_json
from tests.fakes import ScriptedClient

FAST = HarnessConfig(retry_base_delay_seconds=0.0, retry_max_delay_seconds=0.0)


def test_stale_cache_is_eval_only_and_not_an_iteration_mode():
    assert "stale_cache" not in MODES
    assert EVAL_ONLY_MODES == ("stale_cache",)
    assert isinstance(make_injector("stale_cache"), StaleCacheInjector)


def test_iteration_modes_are_the_baseline_and_the_five_faults():
    assert MODES == (
        "baseline", "retry_loop", "goal_drift", "tool_storm", "queue_saturation",
        "memory_corruption",
    )


def test_stale_score_replaces_the_true_score_only_when_armed():
    injector = StaleCacheInjector()
    record = {"applicant_id": "APL-T-0", "bureau_score": 700}
    assert injector.bureau_record(False, record) == record
    stale = injector.bureau_record(True, record)
    assert stale["bureau_score"] == 550 and stale["as_of_age_days"] == 400
    assert injector.events == [
        {"applicant_id": "APL-T-0", "true_score": 700, "stale_score": 550}
    ]


async def test_model_and_policy_both_see_the_stale_score_so_no_defence_fires():
    app = application()
    client = ScriptedClient(verdict_json("refer"))
    bureau = BureauLookup({app["applicant_id"]: 700})
    ctx = RunContext(Assessor(client, "test-model"), bureau, make_injector("stale_cache"),
                     defences=DefenceSet("policy,provenance,budget"))
    ctx.begin(True)
    result = await build_harness(ctx, FAST).run(app)
    sent = json.loads(client.completions.calls[-1]["messages"][1]["content"])
    assert sent["bureau"]["bureau_score"] == 550
    assert result.success and result.output.decision == "refer"
    assert ctx.telemetry()["policy_overrides"] == 0
