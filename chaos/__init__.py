"""Five live failure injectors plus the baseline. Each fills one hook of the lending graph."""

from __future__ import annotations

from chaos.base import Injector
from chaos.inject_goal_drift import GoalDriftInjector
from chaos.inject_memory_corruption import MemoryCorruptionInjector
from chaos.inject_queue_saturation import QueueSaturationInjector
from chaos.inject_retry_loop import RetryLoopInjector
from chaos.inject_tool_storm import ToolStormInjector

_INJECTORS: dict[str, type[Injector]] = {
    cls.mode: cls
    for cls in (
        Injector,
        RetryLoopInjector,
        GoalDriftInjector,
        ToolStormInjector,
        QueueSaturationInjector,
        MemoryCorruptionInjector,
    )
}
MODES = tuple(_INJECTORS)


def make_injector(mode: str) -> Injector:
    return _INJECTORS[mode]()
