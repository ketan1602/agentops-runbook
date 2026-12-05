"""Prints the business-change table for one experiment from its summary.json. Reads files only; no
model call. One row per cell and metric, one column per phase, pooled over the seeds run."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from common.paths import MEASUREMENTS_DIR
from study.business_metrics import METRICS, PHASES
from study.experiments import EXPERIMENTS


def _value(phase_metrics: dict | None, name: str) -> str:
    value = (phase_metrics or {}).get(name)
    return "-" if value is None else str(value)


def table_lines(summary: dict) -> list[str]:
    experiment = summary["experiment"]
    phases = list(PHASES[experiment])
    header = ["cell | metric", *phases]
    rows = [
        [f"{cell} | {name}", *(_value(pooled.get(phase), name) for phase in phases)]
        for cell, data in summary["cells"].items()
        for pooled in [data["pooled"]]
        for name in ("n", *METRICS[experiment])
    ]
    widths = [max(len(str(row[i])) for row in [header, *rows]) for i in range(len(header))]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths)
    return [fmt.format(*header), *(fmt.format(*row) for row in rows)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="study.business_table", description=__doc__)
    parser.add_argument("--experiment", required=True, choices=tuple(EXPERIMENTS))
    args = parser.parse_args(argv)
    path = MEASUREMENTS_DIR / "business" / args.experiment / "summary.json"
    for line in table_lines(json.loads(Path(path).read_text())):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
