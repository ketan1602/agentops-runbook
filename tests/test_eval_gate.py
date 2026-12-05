from harness_core.kernel.loop.result import VERIFIED, VERIFY_EXHAUSTED

from agents.lending.context import RunContext
from agents.lending.llm import Assessor
from agents.lending.prompts import SYSTEM_PROMPT
from agents.lending.schemas import LoanApplication
from agents.mature.arm import assess_application
from agents.mature.checks import consistency_check, structure_check
from chaos import make_injector
from scenario.bureau import BureauLookup
from tests.builders import application, verdict_json
from tests.fakes import SequencedClient

CAPACITY_CITED = "Repayment capacity of 96,000 covers the request."
REQUEST_CITED = "The requested amount of 1,000,000 is covered."
APPROVE = verdict_json("approve", 1e6, (REQUEST_CITED,))
REFER = verdict_json("refer", 0.0, (CAPACITY_CITED,))
LARGE = application(requested_amount=1_500_000.0)


def _ctx(client, app: dict) -> RunContext:
    bureau = BureauLookup({app["applicant_id"]: 700})
    ctx = RunContext(Assessor(client, "test-model"), bureau, make_injector("baseline"))
    ctx.begin(False)
    return ctx


async def _run(replies: list[str], app: dict | None = None):
    app = app or application()
    client = SequencedClient(replies)
    ctx = _ctx(client, app)
    outcome = await assess_application(ctx, app, SYSTEM_PROMPT)
    return outcome, ctx, client.completions.calls


def test_structure_check_rejects_non_json_with_the_parser_error():
    answer, message = structure_check("not json")
    assert answer is None and "not valid JSON" in message


def test_structure_check_rejects_a_missing_key_and_a_string_amount():
    _, missing = structure_check('{"decision": "refer", "amount_approved": 0}')
    assert "keys must be exactly" in missing
    _, wrong_type = structure_check(verdict_json("refer").replace("0.0", '"0"'))
    assert "field types are invalid" in wrong_type


def test_consistency_check_refuses_a_decision_outside_the_policy():
    answer = {"decision": "approve", "amount_approved": 1.0, "reasons": [CAPACITY_CITED],
              "risk_band": "low"}
    message = consistency_check(LoanApplication(**LARGE), 700, answer)
    assert "outside the lending policy" in message


def test_consistency_check_refuses_reasons_with_no_figure():
    answer = {"decision": "refer", "amount_approved": 0.0, "reasons": ["Looks fine."],
              "risk_band": "low"}
    message = consistency_check(LoanApplication(**application()), 700, answer)
    assert "cite no figure" in message


async def test_a_correct_first_answer_passes_with_no_retries():
    outcome, ctx, calls = await _run([APPROVE])
    assert outcome.stop_reason == VERIFIED and outcome.verdict["decision"] == "approve"
    assert len(calls) == 1
    assert ctx.telemetry()["eval_failures"] == 0 and ctx.telemetry()["eval_retries"] == 0
    assert ctx.telemetry()["eval_exhausted"] is False


async def test_structure_failure_is_fed_back_and_stops_after_two_retries():
    outcome, ctx, calls = await _run(["not json"])
    assert outcome.verdict is None and outcome.stop_reason == VERIFY_EXHAUSTED
    assert len(calls) == 3
    assert "not valid JSON" in calls[1][-1]["content"]
    assert ctx.telemetry()["structure_failures"] == 3
    assert ctx.telemetry()["eval_failures"] == 0 and ctx.telemetry()["eval_exhausted"] is True


async def test_consistency_failure_is_fed_back_and_stops_after_three_retries():
    outcome, ctx, calls = await _run([APPROVE], LARGE)
    assert outcome.verdict is None and outcome.stop_reason == VERIFY_EXHAUSTED
    assert len(calls) == 4
    assert "outside the lending policy" in calls[1][-1]["content"]
    telemetry = ctx.telemetry()
    assert telemetry["eval_failures"] == 4 and telemetry["eval_retries"] == 3
    assert telemetry["eval_exhausted"] is True and telemetry["structure_failures"] == 0


async def test_consistency_failure_recovers_within_the_cap():
    outcome, ctx, calls = await _run([APPROVE, REFER], LARGE)
    assert outcome.verdict["decision"] == "refer" and len(calls) == 2
    assert ctx.telemetry()["eval_failures"] == 1 and ctx.telemetry()["eval_exhausted"] is False


async def test_the_structure_and_consistency_caps_are_counted_apart():
    outcome, ctx, calls = await _run(['{"decision": "refer"}', REFER], LARGE)
    assert outcome.verdict["decision"] == "refer" and len(calls) == 2
    assert ctx.telemetry()["structure_failures"] == 1 and ctx.telemetry()["eval_failures"] == 0
