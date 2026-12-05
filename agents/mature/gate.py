"""The eval gate: the kernel verify gate with a retry cap per check kind.

The kernel counts every failure against one budget. This adds the structure cap (2) and the
consistency cap (3) on top, and ends the run past either one. Past a cap the run is unanswered."""

from __future__ import annotations

from collections.abc import Callable

from harness_core.kernel.loop.result import VERIFY_EXHAUSTED, VERIFY_FAILED
from harness_core.kernel.loop.verify import VerifyGate
from harness_core.kernel.tools import CommandResult

from agents.lending.schemas import LoanApplication
from agents.mature.checks import consistency_check, policy_breach, structure_check

STRUCTURE_RETRIES = 2
EVAL_RETRIES = 3
EXIT_STRUCTURE, EXIT_EVAL = 1, 2


class AnswerSandbox:
    """The sandbox the gate runs its command in: it checks the latest model reply."""

    def __init__(
        self, reply: Callable[[], str], app: LoanApplication, bureau_score: int,
        version: str = "v1",
    ) -> None:
        self._reply, self._app, self._score = reply, app, bureau_score
        self._version = version
        self.structure_failures = 0
        self.eval_failures = 0
        self.policy_breaches = 0
        self.answer: dict | None = None

    def run_command(self, cmd: str) -> CommandResult:
        answer, message = structure_check(self._reply())
        if answer is None:
            self.structure_failures += 1
            return CommandResult(EXIT_STRUCTURE, stdout=message)
        if policy_breach(self._app, self._score, answer, self._version):
            self.policy_breaches += 1
        message = consistency_check(self._app, self._score, answer, self._version)
        if not message:
            self.answer = answer
            return CommandResult(0)
        self.eval_failures += 1
        return CommandResult(EXIT_EVAL, stdout=message)

    def close(self) -> None:
        return None


class SplitCapGate(VerifyGate):
    def review(self, res, tracer, add):
        stop = super().review(res, tracer, add)
        if stop is not None:
            return stop
        box = self._sandbox
        spent = box.structure_failures > STRUCTURE_RETRIES or box.eval_failures > EVAL_RETRIES
        return (VERIFY_FAILED, VERIFY_EXHAUSTED) if spent else None


def build_gate(sandbox: AnswerSandbox) -> SplitCapGate:
    return SplitCapGate(sandbox, ["check-answer"], STRUCTURE_RETRIES + EVAL_RETRIES)
