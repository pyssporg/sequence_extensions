"""Resolve a node's constructor options into its ``AttemptPolicy``."""

from ..policy import AttemptPolicy


def resolve_policy(policy, *, timeout, retries, retry_delay, on_attempt) -> AttemptPolicy:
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
