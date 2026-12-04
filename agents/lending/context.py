"""Per-run wiring shared by the graph nodes. Perturbation is the seam the chaos injectors fill."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Protocol

from agents.lending.llm import Assessor, Usage
from scenario.bureau import BureauLookup


class Perturbation(Protocol):
    def bureau_repeats(self, armed: bool) -> int: ...

    def prompt(self, armed: bool, system: str, applicant: dict) -> tuple[str, dict]: ...

    async def invoke(self, armed: bool, call: Callable[[], Awaitable[str]]) -> str: ...


@dataclass
class RunContext:
    assessor: Assessor
    bureau: BureauLookup
    injector: Perturbation
    armed: bool = False

    def begin(self, armed: bool) -> None:
        self.armed = armed
        self.bureau.calls.clear()
        self.assessor.usage = Usage()

    def telemetry(self) -> dict:
        usage = self.assessor.usage
        return {
            "bureau_calls": len(self.bureau.calls),
            "llm_calls": usage.llm_calls,
            "prompt_tokens": usage.prompt_tokens,
            "completion_tokens": usage.completion_tokens,
        }
