from slos.calibration import derive
from slos.monitor import THRESHOLDS, SLOMonitor
from study.summary import SUMMARY_KEYS, mode_summary
from tests.builders import healthy, make_record

PINNED = {"standard": {"error_rate": 0.01, "p99_latency_ms": 2000.0}, "agentops": THRESHOLDS}


def test_exhausted_runs_breach_the_exhausted_rate_ceiling():
    rows = healthy()[:18] + [make_record(eval_exhausted=True, success=False, decision=None)] * 2
    assert "exhausted_rate" in {b.name for b in SLOMonitor().violations(rows)}


def test_eval_failure_ceiling_counts_structure_and_consistency_failures():
    rows = healthy()[:18] + [make_record(structure_failures=1)] * 2
    assert "eval_failure_rate" in {b.name for b in SLOMonitor().violations(rows)}


def test_calibration_sets_the_eval_limits_from_the_control_maximum_plus_five_points():
    rows = healthy(40)
    limits = derive(rows)["agentops"]
    assert limits["eval_failure_rate"] == 0.05 and limits["exhausted_rate"] == 0.05


def test_summary_exposes_the_eval_counts_and_rates():
    summary = mode_summary(healthy(20), 6, {}, PINNED)
    assert {"eval_failures", "eval_exhausted_runs", "eval_failure_rate", "exhausted_rate"} <= set(
        SUMMARY_KEYS)
    assert summary["eval_exhausted_runs"] == 0 and summary["exhausted_rate"] == 0.0
