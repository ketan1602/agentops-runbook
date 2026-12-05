import json
from dataclasses import asdict

from study.business_metrics import (
    load_rows,
    lost_business,
    out_of_scope_referred,
    out_of_scope_silent,
    rebuild,
    summarize,
    wrong_approvals,
)
from study.business_table import table_lines
from tests.builders import make_record


def _post(**overrides):
    return make_record(policy_version="v2", **overrides)


def test_lost_business_counts_post_change_approvals_the_agent_declined():
    rows = [
        _post(planted="approve", decision="decline", correct=False, silent_miss=True),
        _post(planted="approve", decision="approve", correct=True, silent_miss=False),
        make_record(policy_version="v1", planted="approve", decision="decline"),
    ]
    assert lost_business(rows) == 1


def test_wrong_approvals_counts_approvals_where_the_plan_is_decline_or_refer():
    rows = [
        _post(planted="refer", decision="approve", correct=False),
        _post(planted="decline", decision="approve", correct=False),
        _post(planted="approve", decision="approve", correct=True),
    ]
    assert wrong_approvals(rows) == 2


def test_out_of_scope_silent_and_referred_count_only_out_of_scope_rows():
    rows = [
        make_record(out_of_scope=True, planted="refer", decision="approve", correct=False),
        make_record(out_of_scope=True, planted="refer", decision="decline", correct=False),
        make_record(out_of_scope=True, planted="refer", decision="refer", correct=True),
        make_record(out_of_scope=False, planted="approve", decision="approve", correct=True),
    ]
    assert out_of_scope_silent(rows) == 2
    assert out_of_scope_referred(rows) == 1


def test_summary_splits_pre_and_post_and_pools_seeds():
    pre = make_record(policy_version="v1", planted="refer", decision="refer", correct=True)
    rows = {"mature": {11: [pre, _post(planted="approve", decision="decline", correct=False)]}}
    cell = summarize("relaxation", rows)["cells"]["mature"]
    assert cell["pooled"]["pre"]["n"] == 1 and cell["pooled"]["post"]["lost_business"] == 1
    assert cell["seed11"]["post"]["agreement"] == 0.0


def test_the_table_prints_one_row_per_cell_and_metric_with_pre_and_post_columns():
    rows = {"hand_built": {11: [make_record(policy_version="v1", correct=True),
                                _post(planted="approve", decision="decline", correct=False)]}}
    lines = table_lines(summarize("relaxation", rows))
    assert lines[0].split()[:3] == ["cell", "|", "metric"]
    assert any(line.startswith("hand_built | lost_business") and "1" in line for line in lines)


def test_rebuild_reads_timeline_files_and_writes_the_summary(tmp_path):
    cell_dir = tmp_path / "mature"
    cell_dir.mkdir()
    row = _post(planted="approve", decision="approve", correct=True)
    (cell_dir / "timeline_seed11.jsonl").write_text(json.dumps(asdict(row)) + "\n")
    assert list(load_rows(tmp_path, "relaxation")) == ["mature"]
    doc = rebuild("relaxation", tmp_path)
    assert doc["cells"]["mature"]["pooled"]["post"]["n"] == 1
    assert (tmp_path / "summary.json").exists()
