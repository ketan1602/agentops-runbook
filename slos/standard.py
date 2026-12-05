"""Standard monitoring: HTTP-style error rate and p99 latency. It cannot see output quality."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from slos.monitor import Breach
from study.records import RunRecord

PINNED_LIMITS = {"error_rate": 0.01, "p99_latency_ms": 2000.0}


def p99(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(math.ceil(0.99 * len(ordered)) - 1, 0)]


def _error_rate(rows: Sequence[RunRecord], limit: float) -> Breach | None:
    actual = sum(r.escaped for r in rows) / max(len(rows), 1)
    return Breach("error_rate", limit, round(actual, 3)) if actual > limit else None


def _p99_latency(rows: Sequence[RunRecord], limit: float) -> Breach | None:
    actual = p99([r.latency_ms for r in rows])
    return Breach("p99_latency_ms", limit, actual) if actual > limit else None


_CHECKS: dict[str, Callable[[Sequence[RunRecord], float], Breach | None]] = {
    "error_rate": _error_rate,
    "p99_latency_ms": _p99_latency,
}


class StandardMonitor:
    def __init__(self, limits: dict[str, float] = PINNED_LIMITS) -> None:
        self._limits = limits

    def violations(self, rows: Sequence[RunRecord]) -> list[Breach]:
        found = [_CHECKS[name](rows, limit) for name, limit in self._limits.items()]
        return [breach for breach in found if breach is not None]
