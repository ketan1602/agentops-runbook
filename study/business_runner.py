"""Runs one cell of a business-change experiment over its timeline, one JSON row per application."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import structlog
from harness_core import HarnessConfig

from agents.lending.context import RunContext
from agents.lending.defences import DefenceSet
from agents.lending.llm import Assessor
from chaos import make_injector
from scenario.bureau import BureauLookup
from study.arms import ARMS
from study.experiments import EXPERIMENTS
from study.records import RunRecord
from study.scoring import score

log = structlog.get_logger(__name__)


async def run_cell(
    experiment: str,
    cell_name: str,
    seed: int,
    out: Path,
    config: HarnessConfig,
    assessor: Assessor,
    defences: str | None = None,
) -> list[RunRecord]:
    spec = EXPERIMENTS[experiment]
    cell = spec.cells[cell_name]
    cases = spec.timeline(seed)
    bureau = BureauLookup({c.application.applicant_id: c.bureau_score for c in cases})
    label = cell.defences if defences is None else defences
    ctx = RunContext(assessor=assessor, bureau=bureau, injector=make_injector("baseline"),
                     defences=DefenceSet(label))
    execute = ARMS[cell.arm](ctx, config)
    rows: list[RunRecord] = []
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as handle:
        for index, case in enumerate(cases):
            ctx.begin(False, case.policy_version)
            result, escaped = None, None
            try:
                result = await execute(case.application.model_dump(),
                                       cell.prompt_for(case.policy_version))
            except Exception as exc:
                escaped = type(exc).__name__
                log.error("escaped_exception", experiment=experiment, cell=cell_name,
                          index=index, error_type=escaped)
            row = score(index, case, False, result, ctx.telemetry(), escaped,
                        arm=cell.arm, defences=ctx.defences.label)
            handle.write(json.dumps(asdict(row)) + "\n")
            rows.append(row)
    return rows
