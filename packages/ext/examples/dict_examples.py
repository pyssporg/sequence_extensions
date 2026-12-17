"""Small ``dict_ext`` examples: one function per minimal operation."""

from __future__ import annotations

from typing import Any

from sequence_extensions import KeyValueTuple, dict_ext, list_ext


def keyed_scores(cases: list[str], scores: list[float]) -> dict[str, float]:
    """Tie parallel case and score columns into keyed records."""
    return dict(list_ext(scores).to_dict_with_keys(cases))


def passing_scores(records: dict[str, float], threshold: float) -> dict[str, float]:
    """Keep records whose score reaches ``threshold``."""
    return dict(dict_ext(records).filter(lambda _case, score: score >= threshold))


def best_record(records: dict[str, float]) -> KeyValueTuple:
    """Return the record with the largest score as a ``KeyValueTuple``."""
    entries = dict_ext(records)
    top = entries.get_values().max()
    return entries.first(lambda _case, score: score == top)


def rounded_records(records: dict[str, float]) -> dict[str, float]:
    """Round each score to one decimal place as a plain dict."""
    return dict_ext(records).map(lambda case, score: (case, round(score, 1)), cast=dict)


def inverse_records(records: dict[str, float]) -> dict[float, str]:
    """Swap keys and values."""
    return dict(dict_ext(records).inverse())


def format_mapping(mapping: dict[Any, Any], separator: str = ", ") -> str:
    """Render a mapping as ``key : value`` entries joined by ``separator``."""
    return dict_ext(mapping).to_string(separator=separator)
