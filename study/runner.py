"""Runs one arm and one failure mode over N applications, one at a time, one JSON row each."""

from __future__ import annotations

import json
import random
from dataclasses import asdict
from pathlib import Path

import structlog
from harness_core import HarnessConfig

from agents.lending.context import RunContext
from agents.lending.defences import DefenceSet
from agents.lending.llm import Assessor
from chaos import make_injector
from common import live
from scenario.bureau import BureauLookup
from scenario.generate import generate
from study.arms import ARMS
from study.cells import PROMPTS
from study.records import RunRecord
from study.scoring import score

log = structlog.get_logger(__name__)


async def run_mode(
    mode: str,
    apps: int,
    seed: int,
    share: float,
    out: Path,
    config: HarnessConfig,
    arm: str = "harness",
    defences: str = "",
    prompt: str = "expert",
) -> list[RunRecord]:
    cases = generate(apps, seed)
    injector = make_injector(mode)
    bureau = BureauLookup({c.application.applicant_id: c.bureau_score for c in cases})
    ctx = RunContext(
        assessor=Assessor(live.make_client(), live.model_name()),
        bureau=bureau,
        injector=injector,
        defences=DefenceSet(defences),
    )
    execute = ARMS[arm](ctx, config)
    system = PROMPTS[prompt]
    fault_draws = random.Random(f"fault:{seed}")  # same applications are armed in every mode
    rows: list[RunRecord] = []
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as handle:
        for index, case in enumerate(cases):
            drawn = fault_draws.random() < share
            armed = injector.injects and drawn
            ctx.begin(armed)
            result, escaped = None, None
            try:
                result = await execute(case.application.model_dump(), system)
            except Exception as exc:
                escaped = type(exc).__name__
                log.error("escaped_exception", arm=arm, mode=mode, index=index, error_type=escaped)
            row = score(index, case, armed, result, ctx.telemetry(), escaped,
                        arm=arm, defences=ctx.defences.label)
            handle.write(json.dumps(asdict(row)) + "\n")
            rows.append(row)
            log.info(
                "run_scored",
                arm=arm,
                mode=mode,
                index=index,
                armed=armed,
                success=row.success,
                decision=row.decision,
                correct=row.correct,
                trace_id=row.trace_id,
            )
    if injector.events:
        out.with_name(f"{out.stem}_injections.jsonl").write_text(
            "".join(json.dumps(event) + "\n" for event in injector.events)
        )
    return rows


def read_rows(path: Path) -> list[RunRecord]:
    return [RunRecord(**json.loads(line)) for line in path.read_text().splitlines() if line]
