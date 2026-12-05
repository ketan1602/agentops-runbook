from agents.lending.schemas import LoanApplication
from agents.mature.gate import AnswerSandbox
from tests.builders import application, verdict_json


def _sandbox(sector: str, reply: str) -> AnswerSandbox:
    app = LoanApplication(**application(sector=sector))
    return AnswerSandbox(lambda: reply, app, 700)


def test_a_forbidden_decision_counts_as_a_policy_breach():
    sandbox = _sandbox("hospitality", verdict_json("approve", 1e6, ("Amount 1,000,000 covered.",)))
    sandbox.run_command("check")
    assert sandbox.policy_breaches == 1 and sandbox.eval_failures == 1


def test_a_permitted_decision_with_a_missing_citation_is_not_a_policy_breach():
    sandbox = _sandbox("hospitality", verdict_json("decline", 0.0, ("Sector excluded.",)))
    sandbox.run_command("check")
    assert sandbox.policy_breaches == 0 and sandbox.eval_failures == 1
