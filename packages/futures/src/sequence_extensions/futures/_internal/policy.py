"""Attempt policy value object: retry, timeout, and per-attempt reporting."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class AttemptPolicy:
    """Retry, timeout, and per-attempt reporting for one step."""

    timeout: float | None = None
    retries: int = 0
    retry_delay: float = 0.0
    on_attempt: Callable[[int, str, BaseException | None, float], None] | None = None

    @staticmethod
    def _is_number(value) -> bool:
        return not isinstance(value, bool) and isinstance(value, (int, float))

    @staticmethod
    def _positive_or_none(value, name):
        if value is None:
            return None
        if not AttemptPolicy._is_number(value) or not 0 < value < float("inf"):
            raise ValueError(f"{name} must be a positive number or None, got {value!r}")
        return float(value)

    @staticmethod
    def _non_negative(value, name):
        if not AttemptPolicy._is_number(value) or not 0 <= value < float("inf"):
            raise ValueError(f"{name} must be a non-negative number, got {value!r}")
        return float(value)

    @staticmethod
    def _validate_retries(value):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"retries must be a non-negative integer, got {value!r}")
        return value

    @staticmethod
    def resolve(policy, *, timeout, retries, retry_delay, on_attempt) -> "AttemptPolicy":
        if policy is not None:
            if not isinstance(policy, AttemptPolicy):
                raise TypeError(f"policy must be an AttemptPolicy, got {type(policy).__name__}")
            if timeout is not None or retries != 0 or retry_delay != 0.0 or on_attempt is not None:
                raise TypeError(
                    "pass either policy= or timeout/retries/retry_delay/on_attempt, not both"
                )
            return policy
        return AttemptPolicy(
            timeout=timeout, retries=retries, retry_delay=retry_delay, on_attempt=on_attempt
        )

    def __post_init__(self):
        object.__setattr__(
            self, "timeout", AttemptPolicy._positive_or_none(self.timeout, "timeout")
        )
        object.__setattr__(self, "retries", AttemptPolicy._validate_retries(self.retries))
        object.__setattr__(
            self, "retry_delay", AttemptPolicy._non_negative(self.retry_delay, "retry_delay")
        )
        if self.on_attempt is not None and not callable(self.on_attempt):
            raise TypeError(f"on_attempt must be callable, got {type(self.on_attempt).__name__}")
