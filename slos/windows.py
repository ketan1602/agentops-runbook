"""Tumbling windows over the run stream, and the simulated clock that maps windows to minutes."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TypeVar

WINDOW = 20
T = TypeVar("T")


def windows(rows: Sequence[T]) -> list[Sequence[T]]:
    return [rows[start : start + WINDOW] for start in range(0, len(rows) - WINDOW + 1, WINDOW)]


def first_breach_minutes(flags: Sequence[bool], rate: float) -> float | None:
    """Minutes until the first breaching window closes, on the simulated clock."""
    for window_number, breached in enumerate(flags, start=1):
        if breached:
            return round(window_number * WINDOW / rate, 2)
    return None
