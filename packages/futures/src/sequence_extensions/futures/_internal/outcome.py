"""Explicit once-only outcome cell used by steps and evaluations.

It deliberately implements only the behavior the futures library needs, using a
condition variable instead of CPython's private ``Future`` fields.
"""

import concurrent.futures
import threading
import time

PENDING = "pending"
RUNNING = "running"
DONE = "done"
CANCELLED = "cancelled"


def normalise_exception(exc) -> Exception:
    """Return ``exc`` when it is an Exception, else wrap it as RuntimeError."""
    if isinstance(exc, Exception):
        return exc
    return RuntimeError(f"{type(exc).__qualname__}: {exc}")


class Outcome:
    """A small future-like result cell with explicit pending/running states."""

    def __init__(self):
        self._condition = threading.Condition(threading.Lock())
        self._state = PENDING
        self._value = None
        self._exception = None
        self._callbacks = []

    # ------------------------------------------------------------ #
    # Introspection / waiting
    # ------------------------------------------------------------ #
    def done(self) -> bool:
        with self._condition:
            return self._state in (DONE, CANCELLED)

    def cancelled(self) -> bool:
        with self._condition:
            return self._state == CANCELLED

    def running(self) -> bool:
        with self._condition:
            return self._state == RUNNING

    def add_done_callback(self, callback):
        """Call ``callback(outcome)`` once when settled (immediately if done)."""
        with self._condition:
            if self._state not in (DONE, CANCELLED):
                self._callbacks.append(callback)
                return
        callback(self)

    def _wait(self, timeout):
        deadline = None if timeout is None else time.monotonic() + timeout
        with self._condition:
            while self._state not in (DONE, CANCELLED):
                if deadline is None:
                    self._condition.wait()
                    continue
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("outcome wait timed out")
                self._condition.wait(remaining)
            return self._state, self._value, self._exception

    def result(self, timeout=None):
        state, value, exception = self._wait(timeout)
        if state == CANCELLED:
            raise concurrent.futures.CancelledError()
        if exception is not None:
            raise exception
        return value

    def exception(self, timeout=None):
        state, _value, exception = self._wait(timeout)
        if state == CANCELLED:
            raise concurrent.futures.CancelledError()
        return exception

    # ------------------------------------------------------------ #
    # Settlement
    # ------------------------------------------------------------ #
    def set_running(self) -> bool:
        with self._condition:
            if self._state != PENDING:
                return False
            self._state = RUNNING
            return True

    def _finish_locked(self, state, value, exception):
        callbacks = self._callbacks
        self._callbacks = []
        self._state = state
        self._value = value
        self._exception = exception
        self._condition.notify_all()
        return callbacks

    @staticmethod
    def _invoke(callbacks, outcome):
        for callback in callbacks:
            try:
                callback(outcome)
            except BaseException:
                pass

    def set_result(self, value) -> bool:
        with self._condition:
            if self._state in (DONE, CANCELLED):
                return False
            callbacks = self._finish_locked(DONE, value, None)
        self._invoke(callbacks, self)
        return True

    def set_exception(self, exc) -> bool:
        exc = normalise_exception(exc)
        with self._condition:
            if self._state in (DONE, CANCELLED):
                return False
            callbacks = self._finish_locked(DONE, None, exc)
        self._invoke(callbacks, self)
        return True

    def cancel(self) -> bool:
        """Cancel a pending outcome (not one already running)."""
        return self._cancel(only_pending=True)

    def force_cancel(self) -> bool:
        """Cancel a pending or running outcome; settled outcomes are untouched."""
        return self._cancel(only_pending=False)

    def _cancel(self, *, only_pending) -> bool:
        with self._condition:
            if self._state in (DONE, CANCELLED):
                return False
            if only_pending and self._state != PENDING:
                return False
            callbacks = self._finish_locked(CANCELLED, None, None)
        self._invoke(callbacks, self)
        return True
