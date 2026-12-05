import pytest

from study.run import build_parser, main


def test_the_cli_accepts_an_experiment_cell_and_seed():
    args = build_parser().parse_args(
        ["--experiment", "relaxation", "--cell", "mature", "--seed", "11"]
    )
    assert args.experiment == "relaxation" and args.cell == "mature" and args.defences is None


def test_help_lists_the_experiment_flag_and_makes_no_model_call(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--help"])
    assert exit_info.value.code == 0 and "--experiment" in capsys.readouterr().out


def test_hand_built_cell_refuses_defences_before_any_model_setup():
    argv = ["--experiment", "scope", "--cell", "hand_built", "--defences", "scope"]
    with pytest.raises(SystemExit):
        main(argv)


def test_an_unknown_cell_for_the_experiment_is_refused():
    with pytest.raises(SystemExit):
        main(["--experiment", "relaxation", "--cell", "mature_scope"])


def test_the_legacy_flags_are_still_required_without_an_experiment():
    with pytest.raises(SystemExit):
        main(["--iteration", "iter0"])
