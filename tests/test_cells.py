import pytest

from agents.lending.prompts import SYSTEM_PROMPT
from agents.lending.prompts_junior import JUNIOR_SYSTEM_PROMPT
from study.cells import AGENTOPS_CELLS, FOLDER, PROMPTS, cell_for
from study.run import build_parser, main


def test_each_arm_and_prompt_pair_maps_to_its_cell():
    assert cell_for("hand_built", "junior") == "hand_built_junior"
    assert cell_for("hand_built", "expert") == "hand_built_expert"
    assert cell_for("mature", "junior") == "mature_junior"
    assert cell_for("mature", "expert") == "mature_expert"
    assert cell_for("harness", "expert") == "harness"


def test_the_iteration_zero_folder_is_kept_for_hand_built_expert():
    assert FOLDER["hand_built_expert"] == "hand_built"
    assert FOLDER["mature_expert"] == "mature_expert" and FOLDER["harness"] == "harness"


def test_harness_arm_runs_only_the_expert_prompt():
    with pytest.raises(ValueError):
        cell_for("harness", "junior")


def test_prompt_names_resolve_to_the_two_prompts():
    assert PROMPTS == {"junior": JUNIOR_SYSTEM_PROMPT, "expert": SYSTEM_PROMPT}


def test_agentops_slos_go_to_the_harness_and_mature_cells_only():
    assert AGENTOPS_CELLS == {"harness", "mature_junior", "mature_expert"}


def test_cli_accepts_prompt_and_defaults_to_expert():
    args = build_parser().parse_args(["--iteration", "iter1", "--mode", "baseline"])
    assert args.prompt == "expert" and args.arm == "harness"
    args = build_parser().parse_args(
        ["--iteration", "iter1", "--mode", "baseline", "--arm", "hand_built", "--prompt", "expert"]
    )
    assert cell_for(args.arm, args.prompt) == "hand_built_expert"


def test_cli_refuses_a_prompt_the_arm_does_not_run_before_any_model_setup():
    argv = ["--iteration", "iter1", "--mode", "baseline", "--arm", "harness", "--prompt", "junior"]
    with pytest.raises(SystemExit):
        main(argv)


def test_help_lists_the_prompt_flag_and_makes_no_model_call(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--help"])
    assert exit_info.value.code == 0
    assert "--prompt" in capsys.readouterr().out
