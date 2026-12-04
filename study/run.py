"""CLI: python -m study.run --mode retry_loop --apps 60 --rate 6 --seed 0. Live model only."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from harness_core import load_config

from chaos import MODES
from common import live
from common.paths import BASELINE_PATH, CONFIG_PATH, MEASUREMENTS_DIR, RESULTS_PATH
from study.results import write_mode
from study.runner import read_rows, run_mode
from study.summary import false_positive_rates, mode_summary


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="study.run", description=__doc__)
    p.add_argument("--mode", required=True, choices=MODES)
    p.add_argument("--apps", type=int, default=60)
    p.add_argument("--rate", type=float, default=6.0, help="applications per simulated minute")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--share", type=float, default=0.3, help="share of applications affected")
    p.add_argument("--out", type=Path, default=None)
    p.add_argument("--config", type=Path, default=CONFIG_PATH)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    live.load_env()  # the CLI is the only place the environment is loaded
    live.require()
    out = args.out or MEASUREMENTS_DIR / f"{args.mode}.jsonl"
    rows = asyncio.run(
        run_mode(args.mode, args.apps, args.seed, args.share, out, load_config(str(args.config)))
    )
    parameters = {
        "apps": args.apps,
        "rate": args.rate,
        "seed": args.seed,
        "share": args.share,
        "model": live.model_name(),
    }
    baseline_rows = rows if args.mode == "baseline" else read_rows_if_present()
    baseline_rates = false_positive_rates(baseline_rows) if baseline_rows else None
    write_mode(args.mode, mode_summary(rows, args.rate, parameters), baseline_rates)
    print(f"{len(rows)} rows written to {out}; summary in {RESULTS_PATH}")
    return 0


def read_rows_if_present() -> list:
    return read_rows(BASELINE_PATH) if BASELINE_PATH.exists() else []


if __name__ == "__main__":
    raise SystemExit(main())
