"""Standard monitoring: HTTP-style error rate and p99 latency. It cannot see output quality."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from slos.monitor import Breach
from study.records import RunRecord

ERROR_RATE_MAX = 0.01
P99_LATENCY_MAX_MS = 2000


def p99(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(math.ceil(0.99 * len(ordered)) - 1, 0)]


def _check_error_rate(rows: Sequence[RunRecord]) -> Breach | None:
    actual = sum(r.escaped for r in rows) / max(len(rows), 1)
    return (
        Breach("error_rate", ERROR_RATE_MAX, round(actual, 3)) if actual > ERROR_RATE_MAX else None
    )


def _check_p99_latency(rows: Sequence[RunRecord]) -> Breach | None:
    actual = p99([r.latency_ms for r in rows])
    return (
        Breach("p99_latency_ms", P99_LATENCY_MAX_MS, actual)
        if actual > P99_LATENCY_MAX_MS
        else None
    )


_CHECKS: dict[str, Callable[[Sequence[RunRecord]], Breach | None]] = {
    "error_rate": _check_error_rate,
    "p99_latency_ms": _check_p99_latency,
}


class StandardMonitor:
    def violations(self, rows: Sequence[RunRecord]) -> list[Breach]:
        found = [check(rows) for check in _CHECKS.values()]
        return [breach for breach in found if breach is not None]
