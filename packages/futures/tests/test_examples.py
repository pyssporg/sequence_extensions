"""Tests for the futures container examples and their CLI dispatch."""

from __future__ import annotations

from packages.futures.examples import cli, containers, record_outputs


def test_fan_out_list_and_dict():
    assert containers.fan_out_list((1, 2, 3)) == [2, 4, 6]
    assert containers.fan_out_dict({"a": 1, "b": 2}) == {"a": 2, "b": 4}


def test_aggregate_list_and_dict():
    assert containers.aggregate_list((1, 2, 3)) == 12
    assert containers.aggregate_dict({"a": 1, "b": 2}) == 6


def test_containers_are_opaque():
    assert containers.containers_are_opaque() == {
        "list": ["RecursiveFuture", "RecursiveFuture"],
        "list_inner_ran": False,
        "dict": {"first": "RecursiveFuture", "second": "RecursiveFuture"},
        "dict_inner_ran": False,
    }


def test_unpack_returned_futures():
    assert containers.unpack_returned_futures((1, 2, 3)) == [2, 4, 6]


def test_override_container_arguments():
    assert containers.override_container_arguments() == {
        "baseline": {"list": 6, "dict": 3},
        "overridden": {"list": 9, "dict": 12},
        "reset": {"list": 6, "dict": 3},
    }


def test_cli_containers_selector(capsys):
    result = cli.main(["containers"])
    capsys.readouterr()
    assert set(result) == {"containers"}
    assert result["containers"]["list"] == [2, 4, 6, 8]


def test_cli_verbose_prints_inner_workings(capsys):
    result = cli.main(["-v", "containers"])
    out = capsys.readouterr().out
    assert "double-0: 2" in out
    assert "doubled: [2, 4, 6, 8]" in out
    assert result["containers"]["list_total"] == 20


def test_recorded_output_blocks_are_current():
    assert record_outputs.main(["--check"]) == 0
