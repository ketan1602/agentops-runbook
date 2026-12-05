from slos.monitor import THRESHOLDS
from slos.standard import PINNED_LIMITS
from study.summary import SUMMARY_KEYS, mode_summary
from tests.builders import healthy, make_record

PINNED = {"standard": PINNED_LIMITS, "agentops": THRESHOLDS}


def test_summary_has_exactly_the_schema_keys():
    assert set(mode_summary(healthy(), 6, {}, PINNED)) == set(SUMMARY_KEYS)


def test_detection_minutes_come_from_the_breaching_window():
    rows = healthy(40)
    rows[25:] = [
        make_record(success=False, decision=None, correct=False, index=i) for i in range(15)
    ]
    summary = mode_summary(rows, 6, {}, PINNED)
    assert summary["agentops_fired"] and summary["agentops_detection_minutes"] == 6.67
    assert "goal_completion_rate" in summary["agentops_slos_breached"]


def test_clean_run_reports_not_fired_and_no_minutes():
    summary = mode_summary(healthy(40), 6, {}, PINNED)
    assert summary["agentops_fired"] is False and summary["agentops_detection_minutes"] is None
    assert summary["standard_detection_minutes"] is None
    assert PINNED_LIMITS["p99_latency_ms"] == 2000
