"""Runs one failure mode over N applications, one at a time, writing one JSON row each."""

from __future__ import annotations

import json
import random
from dataclasses import asdict
from pathlib import Path

import structlog
from harness_core import HarnessConfig

from agents.lending.app import build_harness
from agents.lending.context import RunContext
from agents.lending.llm import Assessor
from chaos import make_injector
from common import live
from scenario.bureau import BureauLookup
from scenario.generate import generate
from study.records import RunRecord
from study.scoring import score

log = structlog.get_logger(__name__)


async def run_mode(
    mode: str, apps: int, seed: int, share: float, out: Path, config: HarnessConfig
) -> list[RunRecord]:
    cases = generate(apps, seed)
    injector = make_injector(mode)
    bureau = BureauLookup({c.application.applicant_id: c.bureau_score for c in cases})
    ctx = RunContext(
        assessor=Assessor(live.make_client(), live.model_name()), bureau=bureau, injector=injector
    )
    harness = build_harness(ctx, config)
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
                result = await harness.run(case.application.model_dump())
            except Exception as exc:
                escaped = type(exc).__name__
                log.error("escaped_exception", mode=mode, index=index, error_type=escaped)
            row = score(index, case, armed, result, ctx.telemetry(), escaped)
            handle.write(json.dumps(asdict(row)) + "\n")
            rows.append(row)
            log.info(
                "run_scored",
                mode=mode,
                index=index,
                armed=armed,
                success=row.success,
                decision=row.decision,
                correct=row.correct,
                trace_id=row.trace_id,
            )
    return rows


def read_rows(path: Path) -> list[RunRecord]:
    return [RunRecord(**json.loads(line)) for line in path.read_text().splitlines() if line]
