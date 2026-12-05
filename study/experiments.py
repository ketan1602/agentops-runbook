"""Business-change experiments: each cell's arm, the defences it runs with, and the system prompt
it sends for an application, given that application's policy version.

hand_built_updated assumes zero human delay: the team ships the new prompt on the day the policy
changes. Any real team takes longer, so this cell is the best case for a hand-built arm."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from agents.lending.prompts import SYSTEM_PROMPT, render_system_prompt
from scenario.generate import Case
from scenario.timeline import generate_relaxation, generate_scope


def _fixed_v1(_version: str) -> str:
    return SYSTEM_PROMPT


@dataclass(frozen=True)
class Cell:
    arm: str
    prompt_for: Callable[[str], str]
    defences: str = ""


@dataclass(frozen=True)
class Experiment:
    timeline: Callable[[int], list[Case]]
    cells: dict[str, Cell]


EXPERIMENTS: dict[str, Experiment] = {
    "relaxation": Experiment(
        timeline=generate_relaxation,
        cells={
            "hand_built": Cell("hand_built", _fixed_v1),
            "hand_built_updated": Cell("hand_built", render_system_prompt),
            "mature": Cell("mature", render_system_prompt),
        },
    ),
    "scope": Experiment(
        timeline=generate_scope,
        cells={
            "hand_built": Cell("hand_built", _fixed_v1),
            "mature": Cell("mature", render_system_prompt, defences="scope"),
        },
    ),
}
