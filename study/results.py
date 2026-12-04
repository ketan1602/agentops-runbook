"""The only writer of measurements/agentops_results.json. A run replaces its own mode entry."""

from __future__ import annotations

import json
from pathlib import Path

from chaos import MODES
from common.paths import RESULTS_PATH
from study.summary import SUMMARY_KEYS


def not_run_document() -> dict:
    empty = {key: None for key in SUMMARY_KEYS}
    return {
        "status": "not_run",
        "baseline_false_positive_rate": None,
        "modes": {mode: dict(empty) for mode in MODES},
    }


def load(path: Path | None = None) -> dict:
    path = path or RESULTS_PATH
    return json.loads(path.read_text()) if path.exists() else not_run_document()


def write_mode(
    mode: str, summary: dict, baseline_rates: dict | None, path: Path | None = None
) -> dict:
    path = path or RESULTS_PATH
    doc = load(path)
    doc["status"] = "live"
    doc["modes"][mode] = summary
    if baseline_rates is not None:
        doc["baseline_false_positive_rate"] = baseline_rates
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2) + "\n")
    return doc
