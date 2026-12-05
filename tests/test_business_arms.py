import json

from harness_core import HarnessConfig

from agents.lending.context import RunContext
from agents.lending.defences import DefenceSet, ScopeDefence, canonical
from agents.lending.llm import Assessor
from agents.lending.prompts import SYSTEM_PROMPT
from agents.lending.schemas import LoanApplication
from chaos import make_injector
from scenario.bureau import BureauLookup
from study.arms import ARMS
from study.business_runner import run_cell
from study.experiments import EXPERIMENTS
from tests.builders import application, verdict_json
from tests.fakes import VERDICT, ScriptedClient

CONFIG = HarnessConfig()


def _ctx(client, app: dict, defences: str = "") -> RunContext:
    bureau = BureauLookup({app["applicant_id"]: 620})
    return RunContext(Assessor(client, "test-model"), bureau, make_injector("baseline"),
                      defences=DefenceSet(defences))


async def test_mature_arm_sends_the_v2_prompt_after_the_change_and_v1_before():
    prompt_for = EXPERIMENTS["relaxation"].cells["mature"].prompt_for
    system_for = {}
    for version in ("v1", "v2"):
        client = ScriptedClient(verdict_json("refer", 0.0, ("rule 4: capacity met",)))
        app = application(applicant_id=f"APL-{version}")
        ctx = _ctx(client, app)
        ctx.begin(False, version)
        await ARMS["mature"](ctx, CONFIG)(app, prompt_for(version))
        system_for[version] = client.completions.calls[0]["messages"][0]["content"]
    assert "bureau_score >= 650" in system_for["v1"] and "600" not in system_for["v1"]
    assert "bureau_score >= 600" in system_for["v2"] and "650" not in system_for["v2"]


def test_the_fixed_hand_built_cell_uses_the_v1_prompt_for_every_version():
    prompt_for = EXPERIMENTS["relaxation"].cells["hand_built"].prompt_for
    assert prompt_for("v1") == prompt_for("v2") == SYSTEM_PROMPT


async def test_hand_built_updated_switches_prompt_at_the_change_point(tmp_path):
    client = ScriptedClient(VERDICT)
    assessor = Assessor(client, "test-model")
    rows = await run_cell("relaxation", "hand_built_updated", 11, tmp_path / "u.jsonl", CONFIG,
                          assessor)
    prompts = [c["messages"][0]["content"] for c in client.completions.calls]
    assert len(prompts) == 120 and len(rows) == 120
    assert all("bureau_score >= 650" in p for p in prompts[:40])
    assert all("bureau_score >= 600" in p for p in prompts[40:])
    assert [r.policy_version for r in rows[:40]] == ["v1"] * 40


async def test_hand_built_fixed_sends_v1_to_every_application(tmp_path):
    client = ScriptedClient(VERDICT)
    await run_cell("relaxation", "hand_built", 11, tmp_path / "f.jsonl", CONFIG,
                   Assessor(client, "test-model"))
    assert {c["messages"][0]["content"] for c in client.completions.calls} == {SYSTEM_PROMPT}


async def test_scope_refers_out_of_scope_with_zero_model_calls_under_mature(tmp_path):
    client = ScriptedClient(VERDICT)
    rows = await run_cell("scope", "mature", 11, tmp_path / "m.jsonl", CONFIG,
                          Assessor(client, "test-model"))
    out = rows[60:]
    assert all(r.out_of_scope and r.scope_refers and r.llm_calls == 0 for r in out)
    assert all(r.decision == "refer" for r in out)
    assert sum(r.llm_calls for r in rows) == len(client.completions.calls)


async def test_hand_built_sends_out_of_scope_records_to_the_model(tmp_path):
    client = ScriptedClient(VERDICT)
    rows = await run_cell("scope", "hand_built", 11, tmp_path / "h.jsonl", CONFIG,
                          Assessor(client, "test-model"))
    assert len(client.completions.calls) == 120
    payload = json.loads(client.completions.calls[60]["messages"][1]["content"])
    assert payload["application"]["product"] == "invoice_discounting"
    assert all(not r.scope_refers for r in rows)


def test_scope_defence_refers_only_what_the_policy_does_not_cover():
    ctx = _ctx(ScriptedClient(), application())
    ctx.begin(False)
    in_scope = application(product="working_capital")
    assert ScopeDefence().before_assess(ctx, in_scope) is None
    out = ScopeDefence().before_assess(ctx, application(product="invoice_discounting"))
    assert out["decision"] == "refer" and ctx.scope_refers is True


def test_the_schema_accepts_extra_fields_and_keeps_them():
    dumped = LoanApplication(**application(), product="invoice_discounting").model_dump()
    assert dumped["product"] == "invoice_discounting"


def test_scope_is_a_registered_defence():
    assert canonical("scope,policy") == "policy,scope"
