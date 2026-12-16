"""Tests for the small ext example functions and their CLI dispatch."""

from __future__ import annotations

import pytest

from packages.ext.examples import cli, dict_examples, gen_examples, list_examples

RUNS = [
    {"case": "c1", "score": 0.82, "status": "ok"},
    {"case": "c2", "score": 0.91, "status": "ok"},
    {"case": "c3", "score": 0.74, "status": "ok"},
    {"case": "c4", "score": 0.66, "status": "timeout"},
]


def test_list_example_projections():
    finished = list_examples.finished_runs(RUNS)
    assert [run["case"] for run in finished] == ["c1", "c2", "c3"]
    assert list_examples.case_names(finished) == ["c1", "c2", "c3"]
    assert list_examples.score_values(finished) == [0.82, 0.91, 0.74]


def test_list_example_summaries():
    scores = [0.82, 0.91, 0.74]
    assert list_examples.mean_score(scores) == pytest.approx(2.47 / 3)
    assert list_examples.moving_averages(scores, 2) == pytest.approx([0.865, 0.825])
    assert list_examples.total_score(scores) == pytest.approx(2.47)
    assert list_examples.best_case(list_examples.finished_runs(RUNS)) == "c2"


def test_list_example_lookup_and_join():
    assert list_examples.safe_item([1, 2], 9, default="missing") == "missing"
    assert list_examples.join_values(["c1", "c2"]) == "c1, c2"


def test_dict_example_records_and_queries():
    cases = ["c1", "c2", "c3"]
    scores = [0.82, 0.91, 0.74]
    records = dict_examples.keyed_scores(cases, scores)
    assert records == {"c1": 0.82, "c2": 0.91, "c3": 0.74}
    assert dict_examples.passing_scores(records, 0.75) == {"c1": 0.82, "c2": 0.91}
    best = dict_examples.best_record(records)
    assert (best.key, best.value) == ("c2", 0.91)
    assert dict_examples.rounded_records(records) == {"c1": 0.8, "c2": 0.9, "c3": 0.7}
    assert dict_examples.inverse_records(records) == {0.82: "c1", 0.91: "c2", 0.74: "c3"}
    assert dict_examples.format_mapping({"solver": "mock", "cases": 4}) == (
        "solver : mock, cases : 4"
    )


def test_gen_example_bounded_walk():
    assert gen_examples.doubling_stages(1, 64) == [2, 4, 8, 16, 32]


def test_cli_runs_all_examples_by_default(capsys):
    result = cli.main([])
    out = capsys.readouterr().out

    assert result["finished"] == ["c1", "c2", "c3"]
    assert result["scores"] == [0.82, 0.91, 0.74]
    assert result["mean"] == pytest.approx(2.47 / 3)
    assert result["best_case"] == "c2"
    assert result["moving"] == [0.865, 0.825]
    assert result["total"] == pytest.approx(2.47)
    assert result["missing"] == "missing"
    assert result["metadata"] == {"solver": "mock", "cases": 4}
    assert result["by_case"] == {"c1": 0.82, "c2": 0.91, "c3": 0.74}
    assert result["passing"] == {"c1": 0.82, "c2": 0.91}
    assert (result["best"].key, result["best"].value) == ("c2", 0.91)
    assert result["report"] == {"c1": 0.8, "c2": 0.9, "c3": 0.7}
    assert result["inverse"] == {0.82: "c1", 0.91: "c2", 0.74: "c3"}
    assert result["stages"] == [2, 4, 8, 16, 32]
    assert "best:" in out


def test_cli_selector_runs_one_group(capsys):
    list_result = cli.main(["list"])
    list_out = capsys.readouterr().out
    assert set(list_result) == {
        "finished",
        "scores",
        "mean",
        "best_case",
        "moving",
        "total",
        "missing",
    }
    assert "stages:" not in list_out

    dict_result = cli.main(["dict"])
    capsys.readouterr()
    assert set(dict_result) == {"metadata", "by_case", "passing", "best", "report", "inverse"}

    gen_result = cli.main(["gen"])
    gen_out = capsys.readouterr().out
    assert gen_result == {"stages": [2, 4, 8, 16, 32]}
    assert "stages:" in gen_out
