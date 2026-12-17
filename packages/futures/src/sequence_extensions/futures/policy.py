"""Attempt policy: retry, timeout, and per-attempt reporting data.

``AttemptPolicy`` is the policy half of the one front (``GraphFuture``). It is a
frozen value object, so a node can hold it without the shallow-freeze problems of
constructor kwargs: the retry/timeout settings it carries are immutable once set.

Validation mirrors the constructor's contract: ``timeout`` must be a positive
finite number or ``None``, ``retries`` a non-negative integer, ``retry_delay`` a
non-negative finite number, and ``on_attempt`` callable when given.
"""

from collections.abc import Callable
from dataclasses import dataclass

__all__ = ["AttemptPolicy"]


@dataclass(frozen=True)
class AttemptPolicy:
    """Retry, timeout, and per-attempt reporting for one node.

    - ``timeout`` — seconds one attempt may run; ``None`` for no limit. In thread
      mode the attempt runs through ``run_with_timeout`` and cannot be stopped; in
      process mode (``process=True`` on the node) the child is killed.
    - ``retries`` — extra attempts after the first; ``0`` means one attempt.
    - ``retry_delay`` — seconds to wait between attempts; the wait wakes on cancel.
    - ``on_attempt`` — called once per attempt as
      ``on_attempt(attempt, status, error, duration)``; ``attempt`` is 1-based,
      ``status`` is one of ``"ok"``, ``"error"``, ``"timeout"``, or ``"cancelled"``,
      ``error`` is the failure or ``None``, and ``duration`` is monotonic seconds.
      An exception raised by the callback is swallowed.
    """

    timeout: float | None = None
    retries: int = 0
    retry_delay: float = 0.0
    on_attempt: Callable[[int, str, BaseException | None, float], None] | None = None

    @staticmethod
    def is_number(value) -> bool:
        return not isinstance(value, bool) and isinstance(value, (int, float))

    @staticmethod
    def positive_or_none(value, name):
        if value is None:
            return None
        if not AttemptPolicy.is_number(value) or not 0 < value < float("inf"):
            raise ValueError(f"{name} must be a positive number or None, got {value!r}")
        return float(value)

    @staticmethod
    def non_negative(value, name):
        if not AttemptPolicy.is_number(value) or not 0 <= value < float("inf"):
            raise ValueError(f"{name} must be a non-negative number, got {value!r}")
        return float(value)

    @staticmethod
    def validate_retries(value):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"retries must be a non-negative integer, got {value!r}")
        return value

    @staticmethod
    def resolve(policy, *, timeout, retries, retry_delay, on_attempt) -> "AttemptPolicy":
        """Return the ``AttemptPolicy`` for a node from its constructor options.

        ``policy=`` and the flat options are mutually exclusive: pass one or the
        other, not both.  The flat options build an ``AttemptPolicy`` when no
        ``policy`` is given.
        """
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

    def __post_init__(self) -> None:
        object.__setattr__(self, "timeout", AttemptPolicy.positive_or_none(self.timeout, "timeout"))
        object.__setattr__(self, "retries", AttemptPolicy.validate_retries(self.retries))
        object.__setattr__(
            self, "retry_delay", AttemptPolicy.non_negative(self.retry_delay, "retry_delay")
        )
        if self.on_attempt is not None and not callable(self.on_attempt):
            raise TypeError(f"on_attempt must be callable, got {type(self.on_attempt).__name__}")
