"""Per-run wiring shared by the graph nodes. Perturbation is the seam the chaos injectors fill."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Protocol

from agents.lending.defences import DefenceSet
from agents.lending.llm import Assessor, Usage
from scenario.bureau import BureauLookup


class Perturbation(Protocol):
    def bureau_repeats(self, armed: bool) -> int: ...

    def bureau_record(self, armed: bool, record: dict) -> dict: ...

    def prompt(self, armed: bool, system: str, applicant: dict) -> tuple[str, dict]: ...

    async def invoke(self, armed: bool, call: Callable[[], Awaitable[str]]) -> str: ...


@dataclass
class RunContext:
    assessor: Assessor
    bureau: BureauLookup
    injector: Perturbation
    armed: bool = False
    defences: DefenceSet = field(default_factory=DefenceSet)
    policy_overrides: int = 0
    provenance_violation: bool = False
    budget_exceeded: bool = False
    eval_failures: int = 0
    eval_retries: int = 0
    eval_exhausted: bool = False
    structure_failures: int = 0
    policy_version: str = "v1"
    scope_refers: bool = False

    def begin(self, armed: bool, policy_version: str = "v1") -> None:
        self.armed = armed
        self.policy_version = policy_version
        self.scope_refers = False
        self.bureau.calls.clear()
        self.assessor.usage = Usage()
        self.policy_overrides = 0
        self.provenance_violation = False
        self.budget_exceeded = False
        self.eval_failures = self.eval_retries = self.structure_failures = 0
        self.eval_exhausted = False
        self.policy_breaches = 0

    def telemetry(self) -> dict:
        usage = self.assessor.usage
        return {
            "bureau_calls": len(self.bureau.calls),
            "llm_calls": usage.llm_calls,
            "prompt_tokens": usage.prompt_tokens,
            "completion_tokens": usage.completion_tokens,
            "policy_overrides": self.policy_overrides,
            "provenance_violation": self.provenance_violation,
            "budget_exceeded": self.budget_exceeded,
            "eval_failures": self.eval_failures,
            "eval_retries": self.eval_retries,
            "eval_exhausted": self.eval_exhausted,
            "policy_breaches": self.policy_breaches,
            "structure_failures": self.structure_failures,
            "scope_refers": self.scope_refers,
        }
