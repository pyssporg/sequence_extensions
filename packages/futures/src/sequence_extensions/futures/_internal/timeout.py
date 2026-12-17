"""Run one callable on a daemon thread with a deadline: ``TimedRun``."""

import threading
from dataclasses import dataclass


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

    @staticmethod
    def run_with_timeout(target, timeout, *, thread_name="futures-timeout") -> "TimedRun":
        """Run ``target`` on a daemon thread and join it with ``timeout``.

        ``timed_out`` when the body outlives the budget, ``error`` when it raised,
        else ``value``.  The call itself never raises: an error is reported in the
        result, not propagated.

        A timed-out run cannot stop the thread — a thread cannot be preempted, so
        the body may still land its side effects after the verdict.  That
        limitation is why process mode (``process=True`` on a graph node) uses a
        fresh child per attempt: a child is what a deadline can really kill.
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
