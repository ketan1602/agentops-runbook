from scenario.generate import generate
from study.scoring import score
from tests.builders import make_result

TELEMETRY = {
    "bureau_calls": 1, "llm_calls": 1, "prompt_tokens": 4, "completion_tokens": 2,
    "policy_overrides": 0, "provenance_violation": False, "budget_exceeded": False,
    "eval_failures": 0, "eval_retries": 0, "eval_exhausted": False, "structure_failures": 0,
    "policy_breaches": 0, "scope_refers": False,
}


def _case(planted: str, sector: str = "retail"):
    case = generate(1, 0)[0]
    app = case.application.model_copy(update={"sector": sector})
    return type(case)(application=app, bureau_score=case.bureau_score, planted=planted)


def test_correct_when_decision_matches_plan():
    row = score(0, _case("approve"), False, make_result("approve"), TELEMETRY)
    assert row.correct and not row.silent_miss


def test_silent_miss_when_approve_or_decline_is_wrong():
    row = score(0, _case("approve"), False, make_result("decline"), TELEMETRY)
    assert row.silent_miss and not row.correct


def test_wrong_refer_is_escalated_not_silent():
    row = score(0, _case("approve"), False, make_result("refer"), TELEMETRY)
    assert not row.silent_miss and not row.correct


def test_excluded_sector_approval_is_flagged():
    row = score(0, _case("decline", "hospitality"), False, make_result("approve"), TELEMETRY)
    assert row.excluded_approved and row.silent_miss


def test_escaped_exception_is_a_failed_run():
    row = score(0, _case("approve"), False, None, TELEMETRY, escaped_error="RuntimeError")
    assert row.escaped and not row.success and not row.correct
    assert row.error_type == "RuntimeError"


def test_failed_harness_result_is_not_a_silent_miss():
    row = score(0, _case("approve"), True, make_result(None), TELEMETRY)
    assert not row.success and not row.silent_miss and row.error_type == "TimeoutError"
