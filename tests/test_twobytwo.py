from study.twobytwo import table_lines


def _summary(cells: dict) -> dict:
    return {"arms": cells}


def test_table_has_a_header_and_one_row_per_mode_including_baseline_and_metric():
    lines = table_lines(_summary({}))
    assert lines[0].startswith("mode | metric") and "mature_expert" in lines[0]
    assert len(lines) == 1 + 6 * 6


def test_table_shows_each_seed_and_a_dash_for_missing_agentops_detection():
    arm = {"modes": {"goal_drift": {
        "seed0": {"correct_share": 0.5, "agentops_detection_minutes": None},
        "seed1": {"correct_share": 0.25, "agentops_detection_minutes": 6.67},
    }}}
    lines = table_lines(_summary({"hand_built": arm}))
    correct = next(line for line in lines if line.startswith("goal_drift | correct share"))
    assert "0.5 / 0.25" in correct
    agentops = next(line for line in lines if line.startswith("goal_drift | AgentOps"))
    assert "- / 6.67" in agentops
