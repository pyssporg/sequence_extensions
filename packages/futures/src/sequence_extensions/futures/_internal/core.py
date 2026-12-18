"""Shared internal core types with no public futures imports."""

from dataclasses import dataclass


class FutureBase:
    """Internal marker base shared by recursive future steps."""


@dataclass(frozen=True)
class FailureOrigin:
    """The failed step and error that caused a dependent's cancellation."""

    step: FutureBase
    error: BaseException
