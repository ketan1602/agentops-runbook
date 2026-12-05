"""Repo-relative paths, so the CLI and dashboard work from any working directory."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = REPO_ROOT / "config" / "harness.yaml"
MEASUREMENTS_DIR = REPO_ROOT / "measurements"
RESULTS_PATH = MEASUREMENTS_DIR / "agentops_results.json"
CALIBRATION_PATH = MEASUREMENTS_DIR / "calibration.json"
GUIDELINES_DIR = REPO_ROOT / "guidelines"
