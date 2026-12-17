"""Shared attempt bookkeeping for the thread and process engines.

Both engines run one attempt at a time and report it exactly once. This
module holds the claim protocol they share — begin/finish an attempt, who
may report it, the cancellation claim — and the swallowing ``on_attempt``
invocation. Engine mechanics stay in the engines: inline execution with a
cooperative timeout for the thread path, spawn/poll/kill for the process
path.
"""

import threading


class Attempt:
    """Shared per-attempt reporting helper."""

    @staticmethod
    def report_attempt(callback, attempt, status, error, duration) -> None:
        """Invoke ``callback``; its exception is swallowed."""
        if callback is None:
            return
        try:
            callback(attempt, status, error, duration)
        except BaseException:
            pass  # a reporting failure must never affect settlement or retry


class AttemptClaim:
    """Exactly-once report claim for the in-flight attempt."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.active_attempt = None
        self.started = None
        self.reported = False

    def begin(self, attempt, started) -> None:
        with self._lock:
            self.active_attempt = attempt
            self.started = started
            self.reported = False

    def finish(self):
        """End the attempt; ``(attempt, started)`` if this caller reports it."""
        with self._lock:
            if self.active_attempt is None:
                return None
            claimed = not self.reported
            self.reported = True
            attempt, started = self.active_attempt, self.started
            self.active_attempt = None
            self.started = None
            return (attempt, started) if claimed else None

    def claim_cancellation(self):
        """Claim the report for an external cancel; ``(attempt, started)`` or ``None``."""
        with self._lock:
            if self.active_attempt is None or self.reported:
                return None
            self.reported = True
            return (self.active_attempt, self.started)
