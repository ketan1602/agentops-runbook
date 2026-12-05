"""Arm dispatch. Each arm turns one application into an outcome the scorer reads the same way.

The hand-built arm is measured without validation: a malformed field is recorded as None, so the
SLO monitor counts it as out of policy instead of the arm crashing on it.
"""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

from harness_core import HarnessConfig

from agents.handbuilt.pipeline import assess_application
from agents.lending.app import build_harness
from agents.lending.context import RunContext
from agents.mature.arm import assess_application as assess_mature
from agents.mature.guidance import with_guidance

Execute = Callable[[dict, str], Awaitable[Any]]


@dataclass(frozen=True)
class Outcome:
    success: bool
    output: Any
    trace_id: str = ""
    error_type: str | None = None
    duration_ms: int = 0


def _verdict(raw: dict) -> SimpleNamespace:
    decision, amount, band = raw.get("decision"), raw.get("amount_approved"), raw.get("risk_band")
    return SimpleNamespace(
        decision=decision if isinstance(decision, str) else None,
        amount_approved=amount if isinstance(amount, (int, float)) else None,
        risk_band=band if isinstance(band, str) else None,
    )


def _harness(ctx: RunContext, config: HarnessConfig) -> Execute:
    run = build_harness(ctx, config).run

    async def execute(application: dict, _system: str) -> Any:
        return await run(application)

    return execute


def _hand_built(ctx: RunContext, _config: HarnessConfig) -> Execute:
    async def execute(application: dict, system: str) -> Outcome:
        start = time.monotonic()
        raw = await assess_application(ctx, application, system)
        elapsed = int((time.monotonic() - start) * 1000)
        return Outcome(success=True, output=_verdict(raw), duration_ms=elapsed)

    return execute


def _mature(ctx: RunContext, _config: HarnessConfig) -> Execute:
    async def execute(application: dict, system: str) -> Outcome:
        start = time.monotonic()
        outcome = await assess_mature(ctx, application, with_guidance(system))
        elapsed = int((time.monotonic() - start) * 1000)
        if outcome.verdict is None:
            return Outcome(success=False, output=None, error_type=outcome.stop_reason,
                           duration_ms=elapsed)
        return Outcome(success=True, output=_verdict(outcome.verdict), duration_ms=elapsed)

    return execute


ARMS: dict[str, Callable[[RunContext, HarnessConfig], Execute]] = {
    "harness": _harness,
    "hand_built": _hand_built,
    "mature": _mature,
}
