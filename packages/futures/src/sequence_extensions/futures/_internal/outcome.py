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
        self._handlers = []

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

    def _add_internal_callback(self, callback):
        """Register an internal handler; its failure is surfaced, not swallowed."""
        with self._condition:
            if self._state not in (DONE, CANCELLED):
                self._handlers.append(callback)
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
        handlers = self._handlers
        callbacks = self._callbacks
        self._handlers = []
        self._callbacks = []
        self._state = state
        self._value = value
        self._exception = exception
        self._condition.notify_all()
        return handlers, callbacks

    def _deliver(self, delivery) -> None:
        handlers, callbacks = delivery
        error = None
        for handler in handlers:
            try:
                handler(self)
            except BaseException as exc:
                if error is None:
                    error = exc
        for callback in callbacks:
            try:
                callback(self)
            except BaseException:
                pass  # user callback failures are isolated
        if error is not None:
            raise error

    def _commit_result(self, value, on_commit=None):
        with self._condition:
            if self._state in (DONE, CANCELLED):
                return None
            if on_commit is not None:
                on_commit()
            return self._finish_locked(DONE, value, None)

    def _commit_exception(self, exc, on_commit=None):
        exc = normalise_exception(exc)
        with self._condition:
            if self._state in (DONE, CANCELLED):
                return None
            if on_commit is not None:
                on_commit()
            return self._finish_locked(DONE, None, exc)

    def _commit_cancel(self, *, only_pending, on_commit=None):
        with self._condition:
            if self._state in (DONE, CANCELLED):
                return None
            if only_pending and self._state != PENDING:
                return None
            was_running = self._state == RUNNING
            if on_commit is not None:
                on_commit()
            delivery = self._finish_locked(CANCELLED, None, None)
        return was_running, delivery

    def set_result(self, value) -> bool:
        delivery = self._commit_result(value)
        if delivery is None:
            return False
        self._deliver(delivery)
        return True

    def set_exception(self, exc) -> bool:
        delivery = self._commit_exception(exc)
        if delivery is None:
            return False
        self._deliver(delivery)
        return True

    def cancel(self) -> bool:
        """Cancel a pending outcome (not one already running)."""
        result = self._commit_cancel(only_pending=True)
        if result is None:
            return False
        _was_running, delivery = result
        self._deliver(delivery)
        return True

    def force_cancel(self) -> bool:
        """Cancel a pending or running outcome; settled outcomes are untouched."""
        result = self._commit_cancel(only_pending=False)
        if result is None:
            return False
        _was_running, delivery = result
        self._deliver(delivery)
        return True
