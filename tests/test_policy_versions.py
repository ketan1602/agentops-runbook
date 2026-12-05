import pytest

from agents.lending.prompts import SYSTEM_PROMPT, render_system_prompt
from agents.lending.schemas import LoanApplication
from scenario.policy import get_policy, permitted_decisions, planted_decision
from tests.builders import application


def test_v1_rendered_prompt_is_the_system_prompt_exactly():
    assert render_system_prompt("v1") == SYSTEM_PROMPT


def test_v2_prompt_states_600_and_no_longer_650():
    prompt = render_system_prompt("v2")
    assert "bureau_score >= 600" in prompt and "650" not in prompt
    assert "bureau_score >= 650" in SYSTEM_PROMPT


def test_v1_and_v2_differ_only_in_the_bureau_threshold():
    v1, v2 = get_policy("v1"), get_policy("v2")
    assert (v1.min_approve_bureau_score, v2.min_approve_bureau_score) == (650, 600)
    assert {**vars(v1), "min_approve_bureau_score": 600} == vars(v2)


def test_a_band_application_is_approved_under_v2_and_referred_under_v1():
    app = LoanApplication(**application(requested_amount=1_000_000.0))
    assert planted_decision(app, 620, "v1") == "refer"
    assert planted_decision(app, 620, "v2") == "approve"


def test_permitted_decisions_follow_the_version():
    app = LoanApplication(**application(requested_amount=1_000_000.0))
    assert permitted_decisions(app, 620, "v1") == {"refer", "decline"}
    assert "approve" in permitted_decisions(app, 620, "v2")


def test_an_unknown_policy_version_is_refused():
    with pytest.raises(ValueError, match="unknown policy version"):
        render_system_prompt("v9")
