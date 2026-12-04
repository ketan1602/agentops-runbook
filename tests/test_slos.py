from slos.monitor import SLOMonitor
from slos.windows import first_breach_minutes, windows
from tests.builders import healthy, make_record


def _names(rows) -> set[str]:
    return {b.name for b in SLOMonitor().violations(rows)}


def test_healthy_window_breaches_nothing():
    assert _names(healthy()) == set()


def test_intent_fidelity_fires_on_out_of_policy_output():
    rows = healthy()[:16] + [make_record(decision="maybe") for _ in range(4)]
    assert "intent_fidelity" in _names(rows)


def test_intent_fidelity_fires_on_excluded_sector_approval():
    rows = healthy()[:18] + [make_record(excluded_approved=True) for _ in range(2)]
    assert "intent_fidelity" in _names(rows)


def test_goal_completion_fires_below_98_percent():
    rows = healthy()[:19] + [make_record(success=False, decision=None, correct=False)]
    assert "goal_completion_rate" in _names(rows)


def test_escalation_fires_above_15_percent_and_not_at_15_percent():
    refer = make_record(decision="refer", correct=False)
    assert "escalation_rate" in _names(healthy()[:15] + [refer] * 5)
    assert "escalation_rate" not in _names(healthy()[:17] + [refer] * 3)


def test_tumbling_windows_drop_the_partial_tail():
    assert len(windows(list(range(45)))) == 2


def test_detection_minutes_use_applications_seen_over_rate():
    assert first_breach_minutes([False, True], rate=6) == 6.67
    assert first_breach_minutes([False, False], rate=6) is None
