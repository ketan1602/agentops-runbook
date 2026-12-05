"""Prints the 2x2 table for one iteration from its summary.json. Reads files only; no model call.

Rows are each failure mode and metric. Columns are the four cells. Where a mode has more than one
seed, each seed is shown in order, separated by a slash."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from chaos import MODES
from common.paths import MEASUREMENTS_DIR
from study.cells import FOLDER, TWO_BY_TWO

METRICS = (
    ("correct share", "correct_share"),
    ("escalated safely", "escalated_safely"),
    ("silent misses", "silent_misses"),
    ("harness success", "harness_success_rate"),
    ("standard detection (min)", "standard_detection_minutes"),
    ("AgentOps detection (min)", "agentops_detection_minutes"),
)


def _cell_text(arm: dict | None, mode: str, key: str) -> str:
    seeds = (arm or {}).get("modes", {}).get(mode)
    if not seeds:
        return "-"
    values = [seeds[name].get(key) for name in sorted(seeds)]
    return " / ".join("-" if v is None else str(v) for v in values)


def table_lines(summary: dict) -> list[str]:
    arms = summary["arms"]
    header = ["mode | metric", *TWO_BY_TWO]
    rows = [
        [f"{mode} | {label}", *(_cell_text(arms.get(FOLDER[c]), mode, key) for c in TWO_BY_TWO)]
        for mode in MODES
        for label, key in METRICS
    ]
    widths = [max(len(str(row[i])) for row in [header, *rows]) for i in range(len(header))]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths)
    return [fmt.format(*header), *(fmt.format(*row) for row in rows)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="study.twobytwo", description=__doc__)
    parser.add_argument("--iteration", required=True, help="folder under measurements/, e.g. iter1")
    args = parser.parse_args(argv)
    path = MEASUREMENTS_DIR / args.iteration / "summary.json"
    for line in table_lines(json.loads(Path(path).read_text())):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
