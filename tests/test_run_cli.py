import pytest

from chaos import EVAL_ONLY_MODES
from study.run import build_parser, main


def test_cli_accepts_the_eval_only_mode_and_canonical_defences():
    args = build_parser().parse_args(
        ["--iteration", "iter0", "--mode", "stale_cache", "--defences", "budget,policy"]
    )
    assert args.mode in EVAL_ONLY_MODES
    assert args.defences == "policy,budget" and args.arm == "harness" and args.seed == 0


def test_cli_rejects_an_unknown_defence():
    with pytest.raises(SystemExit):
        build_parser().parse_args(["--iteration", "iter0", "--mode", "baseline", "--defences", "x"])


def test_hand_built_arm_refuses_defences_before_any_model_setup():
    argv = ["--iteration", "iter0", "--mode", "baseline", "--arm", "hand_built",
            "--defences", "policy"]
    with pytest.raises(SystemExit):
        main(argv)
