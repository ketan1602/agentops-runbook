from slos.monitor import SLOMonitor
from tests.builders import healthy, make_record


def _names(rows) -> set[str]:
    return {b.name for b in SLOMonitor().violations(rows)}


def test_policy_override_rate_fires_above_five_percent_and_not_at_five_percent():
    assert "policy_override_rate" in _names(healthy()[:18] + [make_record(policy_overrides=1)] * 2)
    assert "policy_override_rate" not in _names(healthy()[:19] + [make_record(policy_overrides=1)])


def test_provenance_violation_rate_fires_on_any_flagged_share_above_limit():
    rows = healthy()[:18] + [make_record(provenance_violation=True)] * 2
    assert "provenance_violation_rate" in _names(rows)


def test_budget_exceeded_rate_fires_on_flagged_runs():
    rows = healthy()[:18] + [make_record(budget_exceeded=True)] * 2
    assert "budget_exceeded_rate" in _names(rows)


def test_healthy_window_breaches_no_flag_slo():
    assert _names(healthy()) == set()
