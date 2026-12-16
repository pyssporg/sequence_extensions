"""Command-line entry point for the ``ext`` examples.

Run from the repository root::

    python packages/ext/examples/cli.py
    python packages/ext/examples/cli.py list
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence

try:
    from . import dict_examples, gen_examples, list_examples
except ImportError:  # pragma: no cover - direct script execution
    import dict_examples
    import gen_examples
    import list_examples

SAMPLE_RUNS = [
    {"case": "c1", "score": 0.82, "status": "ok"},
    {"case": "c2", "score": 0.91, "status": "ok"},
    {"case": "c3", "score": 0.74, "status": "ok"},
    {"case": "c4", "score": 0.66, "status": "timeout"},
]

SELECTORS = ("all", "list", "dict", "gen")


def _sample_runs() -> list[dict]:
    return [dict(run) for run in SAMPLE_RUNS]


def _list_section(runs: list[dict]) -> tuple[dict, list[tuple[str, object]]]:
    finished = list_examples.finished_runs(runs)
    cases = list_examples.case_names(finished)
    scores = list_examples.score_values(finished)
    mean = list_examples.mean_score(scores)
    best = list_examples.best_case(finished)
    moving = [round(value, 3) for value in list_examples.moving_averages(scores, 2)]
    total = list_examples.total_score(scores)
    missing = list_examples.safe_item([1, 2], 9, default="missing")
    result = {
        "finished": cases,
        "scores": scores,
        "mean": mean,
        "best_case": best,
        "moving": moving,
        "total": total,
        "missing": missing,
    }
    lines = [
        ("finished:", list_examples.join_values(cases)),
        ("scores:", list_examples.join_values(scores)),
        ("mean:", round(mean, 3)),
        ("best:", best),
        ("moving:", list_examples.join_values(moving)),
        ("sum:", round(total, 3)),
        ("missing:", missing),
    ]
    return result, lines


def _dict_section(runs: list[dict]) -> tuple[dict, list[tuple[str, object]]]:
    finished = list_examples.finished_runs(runs)
    cases = list_examples.case_names(finished)
    scores = list_examples.score_values(finished)
    metadata = {"solver": "mock", "cases": len(runs)}
    records = dict_examples.keyed_scores(cases, scores)
    passing = dict_examples.passing_scores(records, 0.75)
    best = dict_examples.best_record(records)
    report = dict_examples.rounded_records(records)
    inverse = dict_examples.inverse_records(records)
    result = {
        "metadata": metadata,
        "by_case": records,
        "passing": passing,
        "best": best,
        "report": report,
        "inverse": inverse,
    }
    lines = [
        ("metadata:", dict_examples.format_mapping(metadata)),
        ("passing:", dict_examples.format_mapping(passing)),
        ("first:", f"{best.key} -> {best.value}"),
        ("report:", report),
        ("inverse:", dict_examples.format_mapping(inverse)),
    ]
    return result, lines


def _gen_section() -> tuple[dict, list[tuple[str, object]]]:
    stages = gen_examples.doubling_stages(1, 64)
    return {"stages": stages}, [("stages:", stages)]


def main(argv: Sequence[str] | None = None) -> dict:
    """Run selected examples, print their output, and return the computed values."""
    parser = argparse.ArgumentParser(description="Run the ext sequence-helper examples.")
    parser.add_argument(
        "example",
        nargs="?",
        choices=SELECTORS,
        default="all",
        help="example group to run (default: all)",
    )
    args = parser.parse_args(argv)

    runs = _sample_runs()
    result: dict = {}
    lines: list[tuple[str, object]] = []
    if args.example in ("all", "list"):
        section_result, section_lines = _list_section(runs)
        result.update(section_result)
        lines.extend(section_lines)
    if args.example in ("all", "dict"):
        section_result, section_lines = _dict_section(runs)
        result.update(section_result)
        lines.extend(section_lines)
    if args.example in ("all", "gen"):
        section_result, section_lines = _gen_section()
        result.update(section_result)
        lines.extend(section_lines)

    for label, value in lines:
        print(f"{label:<9} {value}")
    return result


if __name__ == "__main__":
    main()
