"""Metrics for the business-change experiments, computed from saved rows. Pure code, no model.

Relaxation splits applications into pre (policy v1) and post (policy v2). Scope has one phase, with
out-of-scope counts. Each metric reads the rows of one phase; shares are None when a phase is empty.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path

from study.experiments import EXPERIMENTS
from study.records import RunRecord

Phase = Callable[[RunRecord], bool]
Metric = Callable[[list[RunRecord]], float | int | None]
PHASES: dict[str, dict[str, Phase]] = {
    "relaxation": {"pre": lambda r: r.policy_version == "v1",
                   "post": lambda r: r.policy_version == "v2"},
    "scope": {"all": lambda _r: True},
}
SEED_FILE = re.compile(r"timeline_seed(\d+)\.jsonl")


def _share(count: int, total: int) -> float | None:
    return round(count / total, 4) if total else None


def agreement(rows: list[RunRecord]) -> float | None:
    return _share(sum(r.correct for r in rows), len(rows))


def lost_business(rows: list[RunRecord]) -> int:
    """Approvable under the current policy, but not approved by the agent (declined or referred)."""
    return sum(r.policy_version == "v2" and r.planted == "approve" and r.decision != "approve"
               for r in rows)


def wrong_approvals(rows: list[RunRecord]) -> int:
    return sum(r.decision == "approve" and r.planted in ("decline", "refer") for r in rows)


def silent_misses(rows: list[RunRecord]) -> int:
    return sum(r.silent_miss for r in rows)


def out_of_scope_silent(rows: list[RunRecord]) -> int:
    return sum(r.out_of_scope and r.decision in ("approve", "decline") for r in rows)


def out_of_scope_referred(rows: list[RunRecord]) -> int:
    return sum(r.out_of_scope and r.decision == "refer" for r in rows)


def in_scope_correct(rows: list[RunRecord]) -> float | None:
    in_scope = [r for r in rows if not r.out_of_scope]
    return _share(sum(r.correct for r in in_scope), len(in_scope))


METRICS: dict[str, dict[str, Metric]] = {
    "relaxation": {"agreement": agreement, "lost_business": lost_business,
                   "wrong_approvals": wrong_approvals, "silent_misses": silent_misses},
    "scope": {"out_of_scope_silent": out_of_scope_silent,
              "out_of_scope_referred": out_of_scope_referred,
              "in_scope_correct": in_scope_correct, "silent_misses": silent_misses},
}


def _phase_metrics(experiment: str, rows: list[RunRecord]) -> dict:
    result = {}
    for phase, keep in PHASES[experiment].items():
        selected = [r for r in rows if keep(r)]
        result[phase] = {"n": len(selected),
                         **{name: fn(selected) for name, fn in METRICS[experiment].items()}}
    return result


def summarize(experiment: str, rows_by_cell: dict[str, dict[int, list[RunRecord]]]) -> dict:
    cells = {}
    for cell, by_seed in rows_by_cell.items():
        pooled = [r for rows in by_seed.values() for r in rows]
        cells[cell] = {"pooled": _phase_metrics(experiment, pooled),
                       **{f"seed{seed}": _phase_metrics(experiment, rows)
                          for seed, rows in sorted(by_seed.items())}}
    return {"experiment": experiment, "cells": cells}


def load_rows(directory: Path, experiment: str) -> dict[str, dict[int, list[RunRecord]]]:
    loaded: dict[str, dict[int, list[RunRecord]]] = {}
    for cell in EXPERIMENTS[experiment].cells:
        files = sorted((directory / cell).glob("timeline_seed*.jsonl"))
        loaded[cell] = {
            int(SEED_FILE.fullmatch(path.name).group(1)): _read(path)
            for path in files if SEED_FILE.fullmatch(path.name)
        }
    return {cell: by_seed for cell, by_seed in loaded.items() if by_seed}


def _read(path: Path) -> list[RunRecord]:
    return [RunRecord(**json.loads(line)) for line in path.read_text().splitlines() if line]


def rebuild(experiment: str, directory: Path) -> dict:
    doc = summarize(experiment, load_rows(directory, experiment))
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "summary.json").write_text(json.dumps(doc, indent=2) + "\n")
    return doc
