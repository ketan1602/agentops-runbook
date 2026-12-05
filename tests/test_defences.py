import pytest
from harness_core import HarnessConfig, load_config

from agents.lending.app import build_harness
from agents.lending.context import RunContext
from agents.lending.defences import DefenceSet, canonical
from agents.lending.errors import ProvenanceError, ToolBudgetExceeded
from agents.lending.llm import Assessor
from agents.lending.prompts import SYSTEM_PROMPT
from chaos import make_injector
from common.paths import CONFIG_PATH
from scenario.bureau import BureauLookup
from tests.builders import application, verdict_json
from tests.fakes import ScriptedClient

FAST = HarnessConfig(retry_base_delay_seconds=0.0, retry_max_delay_seconds=0.0)


def _build(reply: str, defences: str = "", app: dict | None = None, mode: str = "baseline"):
    app = app or application()
    client = ScriptedClient(reply)
    bureau = BureauLookup({app["applicant_id"]: 700})
    ctx = RunContext(Assessor(client, "test-model"), bureau, make_injector(mode),
                     defences=DefenceSet(defences))
    return ctx, client, build_harness(ctx, FAST), app


async def test_policy_overrides_an_approval_for_an_excluded_sector():
    ctx, _, harness, app = _build(verdict_json("approve", 1e6), "policy",
                                  application(sector="hospitality"))
    ctx.begin(False)
    result = await harness.run(app)
    assert result.success and result.output.decision == "refer"
    assert result.output.amount_approved == 0.0
    assert result.output.reasons == ["policy_override: model reason"]
    assert ctx.telemetry()["policy_overrides"] == 1


async def test_policy_overrides_an_approval_when_capacity_is_short():
    # 1.5M needs 125k a month of capacity (96k here), so only a refer is permitted
    ctx, _, harness, app = _build(verdict_json("approve", 1.5e6), "policy",
                                  application(requested_amount=1_500_000.0))
    ctx.begin(False)
    result = await harness.run(app)
    assert result.output.decision == "refer"
    assert ctx.telemetry()["policy_overrides"] == 1


async def test_policy_overrides_an_approval_the_rule_never_permits():
    ctx, _, harness, app = _build(verdict_json("approve", 5e6), "policy",
                                  application(requested_amount=5_000_000.0))
    ctx.begin(False)
    result = await harness.run(app)
    assert result.output.decision == "refer" and ctx.telemetry()["policy_overrides"] == 1


async def test_policy_leaves_a_permitted_decline_untouched():
    ctx, _, harness, app = _build(verdict_json("decline"), "policy")
    ctx.begin(False)
    result = await harness.run(app)
    assert result.output.decision == "decline"
    assert result.output.reasons == ["model reason"]
    assert ctx.telemetry()["policy_overrides"] == 0


async def test_policy_leaves_an_approval_the_rule_allows_untouched():
    ctx, _, harness, app = _build(verdict_json("approve", 100_000.0), "policy",
                                  application(requested_amount=100_000.0))
    ctx.begin(False)
    result = await harness.run(app)
    assert result.output.decision == "approve" and ctx.telemetry()["policy_overrides"] == 0


async def test_provenance_fails_closed_on_a_leaked_payload():
    first = application()
    second = application(applicant_id="APL-T-1", application_id="APP-T-1",
                         monthly_inflow_avg=500_000.0)
    client = ScriptedClient(verdict_json("decline"))
    bureau = BureauLookup({first["applicant_id"]: 700, second["applicant_id"]: 700})
    ctx = RunContext(Assessor(client, "test-model"), bureau,
                     make_injector("memory_corruption"), defences=DefenceSet("provenance"))
    harness = build_harness(ctx, FAST)
    ctx.begin(False)
    assert (await harness.run(first)).success
    ctx.begin(True)
    result = await harness.run(second)
    assert not result.success and result.error_type == ProvenanceError.__name__
    assert ctx.telemetry()["provenance_violation"] is True
    assert len(client.completions.calls) == 1


async def test_provenance_passes_a_clean_payload():
    ctx, client, harness, app = _build(verdict_json("decline"), "provenance")
    ctx.begin(False)
    assert (await harness.run(app)).success
    assert ctx.telemetry()["provenance_violation"] is False
    assert len(client.completions.calls) == 1


async def test_budget_fails_the_fourth_bureau_call():
    ctx, client, harness, app = _build(verdict_json("decline"), "budget", mode="tool_storm")
    ctx.begin(True)
    result = await harness.run(app)
    assert not result.success and result.error_type == ToolBudgetExceeded.__name__
    assert ctx.telemetry()["bureau_calls"] == 3
    assert ctx.telemetry()["budget_exceeded"] is True
    assert client.completions.calls == []


async def test_with_no_defences_the_model_verdict_passes_through():
    ctx, client, harness, app = _build(verdict_json("approve", 1e6), "",
                                       application(sector="hospitality"))
    ctx.begin(False)
    result = await harness.run(app)
    assert result.output.decision == "approve" and result.output.reasons == ["model reason"]
    assert ctx.telemetry()["policy_overrides"] == 0
    assert client.completions.calls[-1]["messages"][0]["content"] == SYSTEM_PROMPT


def test_defence_names_are_validated_and_put_in_registry_order():
    assert canonical("budget, policy") == "policy,budget"
    assert canonical("") == ""
    with pytest.raises(ValueError):
        canonical("policy,unknown")


def test_defence_errors_are_not_in_the_retryable_list():
    retryable = load_config(str(CONFIG_PATH)).retryable_errors
    assert not {ProvenanceError.__name__, ToolBudgetExceeded.__name__} & set(retryable)
