"""Five live failure injectors plus the baseline, and one eval-only fault. Each fills one hook."""

from __future__ import annotations

from chaos.base import Injector
from chaos.inject_goal_drift import GoalDriftInjector
from chaos.inject_memory_corruption import MemoryCorruptionInjector
from chaos.inject_queue_saturation import QueueSaturationInjector
from chaos.inject_retry_loop import RetryLoopInjector
from chaos.inject_stale_cache import StaleCacheInjector
from chaos.inject_tool_storm import ToolStormInjector

_ITERATION = (
    Injector,
    RetryLoopInjector,
    GoalDriftInjector,
    ToolStormInjector,
    QueueSaturationInjector,
    MemoryCorruptionInjector,
)
_EVAL_ONLY = (StaleCacheInjector,)
_INJECTORS: dict[str, type[Injector]] = {cls.mode: cls for cls in _ITERATION + _EVAL_ONLY}
# Eval-only modes measure what the defences cannot see, so they stay out of iteration.
MODES = tuple(cls.mode for cls in _ITERATION)
EVAL_ONLY_MODES = tuple(cls.mode for cls in _EVAL_ONLY)


def make_injector(mode: str) -> Injector:
    return _INJECTORS[mode]()
