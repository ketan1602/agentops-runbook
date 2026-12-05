import pytest

from slos.calibration import derive
from slos.monitor import SLOMonitor
from slos.standard import StandardMonitor
from tests.builders import healthy, make_record


def _control(windows: int = 3) -> list:
    rows = healthy(20 * windows)
    rows[5] = make_record(index=5, success=False, decision=None, correct=False, latency_ms=3000)
    return rows


def test_derived_limits_sit_outside_the_control_windows():
    limits = derive(_control())
    assert limits["control_windows"] == 3
    assert limits["standard"]["p99_latency_ms"] == round(3000 * 1.25, 1)
    assert limits["agentops"]["goal_completion_rate"] == round(0.95 - 0.05, 4)
    assert limits["agentops"]["escalation_rate"] == 0.05


def test_control_rows_do_not_breach_their_own_calibrated_monitors():
    rows = _control()
    limits = derive(rows)
    windows = [rows[i : i + 20] for i in (0, 20, 40)]
    assert not any(StandardMonitor(limits["standard"]).violations(w) for w in windows)
    assert not any(SLOMonitor(limits["agentops"]).violations(w) for w in windows)


def _flagged_control() -> list:
    rows = healthy(60)
    rows[3] = make_record(index=3, policy_overrides=1)
    rows[25] = make_record(index=25, provenance_violation=True)
    rows[45] = make_record(index=45, budget_exceeded=True)
    return rows


def test_flag_slo_limits_are_the_worst_control_window_plus_five_points():
    limits = derive(_flagged_control())["agentops"]
    assert limits["policy_override_rate"] == 0.1
    assert limits["provenance_violation_rate"] == 0.1
    assert limits["budget_exceeded_rate"] == 0.1


def test_flag_slo_limits_do_not_breach_their_own_control_windows():
    rows = _flagged_control()
    limits = derive(rows)
    windows = [rows[i : i + 20] for i in (0, 20, 40)]
    assert not any(SLOMonitor(limits["agentops"]).violations(w) for w in windows)


def test_calibration_needs_a_full_window():
    with pytest.raises(ValueError):
        derive(healthy(5))
