"""Thread-mode attempt engine: one node's attempts on worker threads."""

import time

from .attempt import Attempt
from .chaining import Chaining
from .timeout import TimedRun


class ThreadAttempt:
    """Run one node's thread-mode attempts with timeout, retries, and reporting.

    Reads the node's declared attempt policy; the node owns the future, the
    cancel flag, and the in-flight claim.  ``run`` settles the node's future
    through its own result path and never propagates: a terminal failure
    settles as the node's exception.
    """

    def __init__(self, node, args, kwargs, *, epoch=None):
        self.node = node
        self.args = args
        self.kwargs = kwargs
        self.epoch = node._epoch if epoch is None else epoch

    def run(self) -> None:
        """Attempt loop: one attempt at a time until success, cancel, or end."""
        node = self.node
        total = node._retries + 1
        for attempt in range(1, total + 1):
            if self.is_cancelled():
                return
            with node._lock:
                if self.is_stale():
                    return
                claim = node._attempt_claim
            started = time.monotonic()
            claim.begin(attempt, started)
            status, error, value = self.attempt_once(attempt)
            if self.is_stale():
                return
            cancelled = self.is_cancelled()
            duration = time.monotonic() - started
            finished = claim.finish()
            if finished is not None:
                attempt_n, _ = finished
                if cancelled:
                    Attempt.report_attempt(
                        node._on_attempt, attempt_n, "cancelled", None, duration
                    )
                else:
                    Attempt.report_attempt(
                        node._on_attempt, attempt_n, status, error, duration
                    )
            if self.is_cancelled():
                return
            if status == "ok":
                Chaining.complete_result(node, value, epoch=self.epoch)
                return
            if attempt == total:
                node.settle_exception(error, epoch=self.epoch)
                return
            if node._retry_delay and node._cancel_event.wait(node._retry_delay):
                return

    def is_stale(self) -> bool:
        """True when this attempt belongs to an invalidated evaluation epoch."""
        return self.epoch != self.node._epoch

    def is_cancelled(self) -> bool:
        """True when the node was cancelled, invalidated, or already settled."""
        return (
            self.is_stale()
            or self.node._cancel_event.is_set()
            or self.node.future.done()
        )

    def attempt_once(self, attempt):
        """Run one attempt; return ``(status, error, value)``."""
        node = self.node
        if node._timeout is not None:
            outcome = TimedRun.run_with_timeout(
                lambda: node.function(*self.args, **self.kwargs),
                node._timeout,
                thread_name="graph-attempt",
            )
            if outcome.timed_out:
                return (
                    "timeout",
                    TimeoutError(f"attempt {attempt} exceeded {node._timeout} s"),
                    None,
                )
            if outcome.error is not None:
                return "error", outcome.error, None
            return "ok", None, outcome.value
        try:
            value = node.function(*self.args, **self.kwargs)
        except BaseException as exc:
            return "error", exc, None
        return "ok", None, value
