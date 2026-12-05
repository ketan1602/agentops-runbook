"""One run: an arm, a prompt, a failure mode and a seed, written under measurements/<iteration>/.

Business-change experiments run with --experiment and --cell instead of --iteration and --mode.
This is the only entry point that calls a model. --help makes no model call.
"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

import structlog
from harness_core import load_config

from agents.lending.defences import canonical
from agents.lending.llm import Assessor
from chaos import EVAL_ONLY_MODES, MODES
from common import live
from common.paths import CONFIG_PATH, MEASUREMENTS_DIR
from study.arms import ARMS
from study.business_metrics import rebuild as rebuild_business
from study.business_runner import run_cell
from study.cells import FOLDER, PROMPTS, cell_for
from study.experiments import EXPERIMENTS
from study.runner import run_mode
from study.summarize import CONTROL_SEEDS, HOLDOUT_SEED, rebuild

log = structlog.get_logger(__name__)


def _defence_list(text: str) -> str:
    try:
        return canonical(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="study.run", description=__doc__)
    p.add_argument("--iteration", help="folder under measurements/, e.g. iter1")
    p.add_argument("--arm", default="harness", choices=tuple(ARMS))
    p.add_argument("--prompt", default="expert", choices=tuple(PROMPTS),
                   help="junior: vague prompt; expert: numbered policy (default)")
    p.add_argument("--defences", type=_defence_list, default=None,
                   help="comma list from: policy, provenance, budget, scope (default: none; "
                        "the scope experiment's mature cell uses scope)")
    p.add_argument("--mode", choices=MODES + EVAL_ONLY_MODES)
    p.add_argument("--experiment", choices=tuple(EXPERIMENTS),
                   help="business-change experiment: relaxation or scope")
    p.add_argument("--cell", help="cell of the experiment, e.g. hand_built or mature")
    p.add_argument("--apps", type=int, default=60)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--share", type=float, default=0.3, help="share of applications affected")
    p.add_argument("--out", type=Path, default=None, help="default: the iteration layout")
    p.add_argument("--config", type=Path, default=CONFIG_PATH)
    return p


def _run_experiment(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    spec = EXPERIMENTS[args.experiment]
    if args.cell not in spec.cells:
        parser.error(f"--cell must be one of {list(spec.cells)} for {args.experiment}")
    cell = spec.cells[args.cell]
    defences = cell.defences if args.defences is None else args.defences
    if cell.arm == "hand_built" and defences:
        parser.error("the hand_built arm has no defences; drop --defences")
    live.load_env()
    live.require()
    directory = MEASUREMENTS_DIR / "business" / args.experiment
    out = args.out or directory / args.cell / f"timeline_seed{args.seed}.jsonl"
    assessor = Assessor(live.make_client(), live.model_name())
    asyncio.run(run_cell(args.experiment, args.cell, args.seed, out, load_config(str(args.config)),
                         assessor, defences))
    summary = directory / "summary.json"
    rebuild_business(args.experiment, directory)
    print(out)
    print(summary)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.experiment:
        return _run_experiment(parser, args)
    if not (args.iteration and args.mode):
        parser.error("--iteration and --mode are required, or use --experiment and --cell")
    defences = args.defences or ""
    try:
        folder = FOLDER[cell_for(args.arm, args.prompt)]
    except ValueError as exc:
        parser.error(str(exc))
    if args.arm == "hand_built" and defences:
        parser.error("the hand_built arm has no defences; drop --defences")
    live.load_env()  # the CLI is the only place the environment is loaded
    live.require()
    iteration_dir = MEASUREMENTS_DIR / args.iteration
    out = args.out or iteration_dir / folder / f"{args.mode}_seed{args.seed}.jsonl"
    rows = asyncio.run(
        run_mode(args.mode, args.apps, args.seed, args.share, out,
                 load_config(str(args.config)), args.arm, defences, args.prompt)
    )
    rebuild(iteration_dir, CONTROL_SEEDS, HOLDOUT_SEED)
    log.info("run_complete", arm=args.arm, prompt=args.prompt, mode=args.mode, seed=args.seed,
             rows=len(rows), out=str(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
