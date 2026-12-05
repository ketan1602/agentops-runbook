"""Rebuilds one iteration's per-arm calibration and summary from saved rows. Reads files only."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path

import structlog

from chaos import EVAL_ONLY_MODES, MODES
from slos.calibration import derive, write
from slos.monitor import THRESHOLDS
from slos.standard import PINNED_LIMITS
from study.cells import AGENTOPS_CELLS, FOLDER
from study.records import RunRecord
from study.runner import read_rows
from study.summary import false_positive_rates, mode_summary

log = structlog.get_logger(__name__)
RATE_PER_MIN = 6.0
CONTROL_SEEDS = (0, 1, 5, 6)
HOLDOUT_SEED = 2
ALL_MODES = MODES + EVAL_ONLY_MODES
PINNED = {"standard": PINNED_LIMITS, "agentops": THRESHOLDS}


def rebuild(directory: Path, control_seeds: Sequence[int], holdout_seed: int) -> dict:
    arms = {}
    for cell, folder in FOLDER.items():
        summary = _arm(directory / folder, control_seeds, holdout_seed, cell in AGENTOPS_CELLS)
        if summary is not None:
            arms[folder] = summary
    doc = {
        "iteration": directory.name,
        "rate_per_min": RATE_PER_MIN,
        "control_seeds": list(control_seeds),
        "holdout_seed": holdout_seed,
        "arms": arms,
    }
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "summary.json").write_text(json.dumps(doc, indent=2) + "\n")
    return doc


def _rows(arm_dir: Path, mode: str, seed: int) -> list[RunRecord]:
    path = arm_dir / f"{mode}_seed{seed}.jsonl"
    return read_rows(path) if path.exists() else []


def _seeds(arm_dir: Path, mode: str) -> list[int]:
    pattern = re.compile(rf"{mode}_seed(\d+)\.jsonl")
    matches = (pattern.fullmatch(p.name) for p in arm_dir.glob("*.jsonl"))
    return sorted(int(m.group(1)) for m in matches if m)


def _arm(
    arm_dir: Path, control_seeds: Sequence[int], holdout_seed: int, agentops: bool
) -> dict | None:
    controls = [row for seed in control_seeds for row in _rows(arm_dir, "baseline", seed)]
    if not controls:
        log.warning("no_control_rows", arm=arm_dir.name, seeds=list(control_seeds))
        return None
    calibration = derive(controls)
    if not agentops:
        calibration.pop("agentops")
    sources = [
        f"baseline_seed{s}.jsonl" for s in control_seeds
        if (arm_dir / f"baseline_seed{s}.jsonl").exists()
    ]
    write(arm_dir / "calibration.json", calibration, sources)
    return {
        "calibration": {"sources": sources, **calibration},
        "holdout": _holdout(arm_dir, holdout_seed, calibration, agentops),
        "modes": {mode: _modes(arm_dir, mode, calibration, agentops) for mode in ALL_MODES},
    }


def _holdout(arm_dir: Path, seed: int, calibration: dict, agentops: bool) -> dict | None:
    rows = _rows(arm_dir, "baseline", seed)
    if not rows:
        return None
    return {
        "file": f"baseline_seed{seed}.jsonl",
        "calibrated_false_positive_rate": false_positive_rates(rows, calibration, agentops),
        "pinned_false_positive_rate": false_positive_rates(rows, PINNED, agentops),
    }


def _modes(arm_dir: Path, mode: str, calibration: dict, agentops: bool) -> dict | None:
    seeds = _seeds(arm_dir, mode)
    if not seeds:
        return None
    summaries = {}
    for seed in seeds:
        rows = _rows(arm_dir, mode, seed)
        parameters = {"apps": len(rows), "seed": seed}
        summaries[f"seed{seed}"] = mode_summary(
            rows, RATE_PER_MIN, parameters, calibration, agentops
        )
    return summaries
