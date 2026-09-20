"""Chaos injection simulators for the AgentOps runbook.

Each simulator creates mock HarnessResult objects representing a specific failure mode
without making any real API calls.
"""
from chaos.inject_goal_drift import simulate_goal_drift
from chaos.inject_memory_corruption import simulate_memory_corruption
from chaos.inject_queue_saturation import simulate_queue_saturation
from chaos.inject_retry_loop import simulate_retry_loop
from chaos.inject_tool_storm import simulate_tool_storm

_SIMULATORS = {
    "retry_loop": simulate_retry_loop,
    "goal_drift": simulate_goal_drift,
    "tool_storm": simulate_tool_storm,
    "queue_saturation": simulate_queue_saturation,
    "memory_corruption": simulate_memory_corruption,
}

__all__ = [
    "_SIMULATORS",
    "simulate_goal_drift",
    "simulate_memory_corruption",
    "simulate_queue_saturation",
    "simulate_retry_loop",
    "simulate_tool_storm",
]
