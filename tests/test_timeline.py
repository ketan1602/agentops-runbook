from agents.lending.schemas import LoanApplication
from scenario.policy import PRODUCT, SECTORS, planted_decision
from scenario.timeline import BAND, generate_relaxation, generate_scope


def _in_band(case) -> bool:
    return BAND[0] <= case.bureau_score <= BAND[1]


def test_applications_before_the_change_are_v1_and_the_rest_are_v2():
    cases = generate_relaxation(11, n=120, change_at=40)
    assert [c.policy_version for c in cases[:40]] == ["v1"] * 40
    assert [c.policy_version for c in cases[40:]] == ["v2"] * 80


def test_each_planted_decision_is_the_rule_for_its_version():
    for case in generate_relaxation(11):
        assert planted_decision(case.application, case.bureau_score, case.policy_version) == (
            case.planted
        )


def test_about_a_quarter_of_applications_score_in_the_600_to_649_band():
    cases = generate_relaxation(11)
    share = sum(_in_band(c) for c in cases) / len(cases)
    assert 0.15 <= share <= 0.35


def test_about_half_of_the_band_meets_the_approve_capacity_rule():
    band = [c for c in generate_relaxation(11) if _in_band(c)]
    met = sum(c.planted == "approve" or c.application.sector == "hospitality" for c in band)
    assert 0.25 <= met / len(band) <= 0.75


def test_out_of_scope_applications_arrive_after_the_first_sixty():
    cases = generate_scope(11)
    in_scope, out = cases[:60], cases[60:]
    assert all(c.application.product == PRODUCT for c in in_scope)
    assert all(c.application.sector in SECTORS and not c.out_of_scope for c in in_scope)
    assert all(c.out_of_scope and c.planted == "refer" for c in out)
    assert all(c.application.product == "invoice_discounting" for c in out)
    assert all(c.application.sector == "logistics" for c in out)


def test_out_of_scope_records_carry_fields_the_schema_never_declared():
    record = generate_scope(11)[60].application
    assert isinstance(record, LoanApplication)
    dumped = record.model_dump()
    assert dumped["buyer_id"].startswith("BUY-") and dumped["invoice_value"] > 0
