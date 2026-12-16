"""Small ``list_ext`` examples: one function per minimal operation."""

from __future__ import annotations

from typing import Any

from sequence_extensions import list_ext


def finished_runs(runs: list[dict]) -> list[dict]:
    """Keep runs whose status is ``"ok"``."""
    return list(list_ext(runs).filter(lambda run: run["status"] == "ok"))


def case_names(runs: list[dict]) -> list[str]:
    """Project each run to its case name."""
    return list(list_ext(runs).map(lambda run: run["case"]))


def score_values(runs: list[dict]) -> list[float]:
    """Project each run to its score."""
    return list(list_ext(runs).map(lambda run: run["score"]))


def mean_score(scores: list[float]) -> float:
    """Return the arithmetic mean of the scores."""
    return list_ext(scores).average()


def best_case(runs: list[dict]) -> str:
    """Return the case name with the highest score."""
    top = list_ext(score_values(runs)).max()
    return list_ext(runs).first(lambda run: run["score"] == top)["case"]


def moving_averages(scores: list[float], size: int = 2) -> list[float]:
    """Return the mean of each sliding window of ``size`` scores."""
    return [window.average() for window in list_ext(scores).window(size)]


def total_score(scores: list[float]) -> float:
    """Fold the scores with addition."""
    return list_ext(scores).reduce(lambda left, right: left + right)


def safe_item(items: list[Any], index: int, default: Any = None) -> Any:
    """Return ``items[index]``, or ``default`` when the index is out of range."""
    return list_ext(items).get_item_or_default(index, default=default)


def join_values(values: list[Any], separator: str = ", ") -> str:
    """Join the values as text with ``separator``."""
    return list_ext(values).to_string(separator=separator)
