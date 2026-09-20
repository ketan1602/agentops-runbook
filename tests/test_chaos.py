"""Tests for chaos injection simulators and their SLO triggering behaviour."""
import pytest

from chaos import (
    simulate_goal_drift,
    simulate_memory_corruption,
    simulate_queue_saturation,
    simulate_retry_loop,
    simulate_tool_storm,
)
from slos.monitor import SLOMonitor


def test_retry_loop_triggers_completion_rate():
    results = simulate_retry_loop(n_runs=10)
    assert len(results) == 10
    violations = SLOMonitor().violations(results)
    names = {v.name for v in violations}
    assert "goal_completion_rate" in names
    completion = sum(r.success for r in results) / 10
    assert completion == pytest.approx(0.3)


def test_goal_drift_triggers_intent_fidelity():
    results = simulate_goal_drift(n_runs=10)
    assert len(results) == 10
    violations = SLOMonitor().violations(results)
    names = {v.name for v in violations}
    assert "intent_fidelity" in names
    assert all(r.success for r in results)


def test_tool_storm_triggers_escalation_rate():
    results = simulate_tool_storm(n_runs=10)
    assert len(results) == 10
    violations = SLOMonitor().violations(results)
    names = {v.name for v in violations}
    assert "escalation_rate" in names
    assert all(r.success for r in results)


def test_queue_saturation_triggers_completion_rate():
    results = simulate_queue_saturation(n_runs=10)
    assert len(results) == 10
    violations = SLOMonitor().violations(results)
    names = {v.name for v in violations}
    assert "goal_completion_rate" in names
    completion = sum(r.success for r in results) / 10
    assert completion == pytest.approx(0.5)


def test_memory_corruption_triggers_intent_fidelity():
    results = simulate_memory_corruption(n_runs=10)
    assert len(results) == 10
    violations = SLOMonitor().violations(results)
    names = {v.name for v in violations}
    assert "intent_fidelity" in names
    assert all(r.success for r in results)
