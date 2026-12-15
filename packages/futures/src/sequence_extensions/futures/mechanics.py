"""Generic future mechanics: no policy, no run log, no run identity.

Every helper here is what a caller needs before a scheduling decision exists:
run one callable with a deadline, forward one settlement into another future,
cancel what is still pending, read a nested structure of futures, and wait for
everything. Run policy — attempts, backoff, verdicts, and the audit log — stays
in ``flow``; this module owns none of it.

It imports the standard library plus this package's settlement rule, and
nothing from ``sequence_extensions.flow``, so either layer can adopt it
without inverting an edge.
"""

import concurrent.futures
import threading
from dataclasses import dataclass

from . import _settlement


@dataclass(frozen=True)
class TimedRun:
    """Outcome of a daemon-thread run joined with a deadline.

    Exactly one state applies, reported by :attr:`succeeded`, :attr:`failed`,
    or :attr:`timed_out`.
    """

    value: object = None
    error: BaseException | None = None
    timed_out: bool = False

    @property
    def succeeded(self) -> bool:
        """The body returned before the deadline."""
        return not self.timed_out and self.error is None

    @property
    def failed(self) -> bool:
        """The body raised before the deadline."""
        return self.error is not None

    @property
    def state(self) -> str:
        """``"ok"``, ``"error"``, or ``"timed_out"``."""
        if self.timed_out:
            return "timed_out"
        if self.error is not None:
            return "error"
        return "ok"


def run_with_timeout(target, timeout, *, thread_name="futures-timeout") -> TimedRun:
    """Run ``target`` on a daemon thread and join it with ``timeout``.

    ``timed_out`` when the body outlives the budget, ``error`` when it raised,
    else ``value``.  The call itself never raises: an error is reported in the
    result, not propagated.

    A timed-out run cannot stop the thread — a thread cannot be preempted, so
    the body may still land its side effects after the verdict.  That
    limitation is why :class:`ProcessFuture` exists: a child process is what a
    deadline can actually kill.
    """
    box = {}

    def runner():
        try:
            box["value"] = target()
        except BaseException as exc:
            box["error"] = exc

    thread = threading.Thread(target=runner, name=thread_name, daemon=True)
    thread.start()
    thread.join(timeout)
    if thread.is_alive():
        return TimedRun(timed_out=True)
    if "error" in box:
        return TimedRun(error=box["error"])
    return TimedRun(value=box.get("value"))


def chain(source, target):
    """Settle ``target`` with ``source``'s outcome when ``source`` settles.

    Exactly one settlement crosses: a cancelled source cancels the target, a
    raised source settles the target's exception (a ``BaseException`` is
    normalised by the shared :func:`settle_exception` rule), and a result is
    set as the target's result.  A target that is already done keeps its
    settlement, and the cancellation race is swallowed.  Returns ``target``.
    """

    def forward(_settled):
        try:
            value = source.result()
        except concurrent.futures.CancelledError:
            target.cancel()
            return
        except BaseException as exc:
            _settlement.settle_exception(target, exc)
            return
        try:
            target.set_result(value)
        except concurrent.futures.InvalidStateError:
            pass

    source.add_done_callback(forward)
    return target


def cancel_pending(futures) -> int:
    """Cancel every not-done future and return how many were cancelled.

    A future that settles while the cancel is attempted (the cancellation
    race) is skipped without raising.
    """
    cancelled = 0
    for future in futures:
        if future.done():
            continue
        try:
            if future.cancel():
                cancelled += 1
        except concurrent.futures.InvalidStateError:
            pass
    return cancelled


def collect(structure):
    """Replace every future leaf in ``structure`` with its ``result()``.

    Nested ``list``, ``tuple``, and ``dict`` values are walked and rebuilt with
    the same shape and order; any other leaf, including a dict key, passes
    through unchanged.  An exception raised by a future propagates.
    """
    if isinstance(structure, concurrent.futures.Future):
        return structure.result()
    if isinstance(structure, dict):
        return {key: collect(value) for key, value in structure.items()}
    if isinstance(structure, list):
        return [collect(item) for item in structure]
    if isinstance(structure, tuple):
        return tuple(collect(item) for item in structure)
    return structure


def wait_all(futures) -> None:
    """Wait for every future, swallowing the failures already recorded.

    An exception or cancellation is dropped here on purpose: the caller holds
    the outcome somewhere else (a run log, a verdict) and only needs every
    future settled before it returns.
    """
    for future in futures:
        try:
            future.result()
        except Exception:
            pass
