"""Shared internal core types with no public futures imports."""

from dataclasses import dataclass


class FutureBase:
    """Internal marker base shared by recursive future steps."""


def function_name(function) -> str:
    """Deterministic display name for a callable or arbitrary function-like value."""
    name = getattr(function, "__name__", None)
    if isinstance(name, str) and name:
        return name
    qualname = getattr(function, "__qualname__", None)
    if isinstance(qualname, str) and qualname:
        return qualname
    return type(function).__name__


@dataclass(frozen=True)
class FailureOrigin:
    """The failed step and error that caused a dependent's cancellation."""

    step: FutureBase
    error: BaseException
