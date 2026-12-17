"""Child-process attempt engine: one spawned child per attempt.

This is the process half of ``GraphFuture`` when a node is built with
``process=True``: CPU-bound bodies, isolation from the parent's memory, a
timeout that really stops the work, a retry count, and a cancel/kill that
really stops it. It is private to the futures package — the one front is
``GraphFuture``.

One child process per attempt, on a ``spawn`` context, is what makes the
guarantees real. A thread cannot be preempted, and a worker inside a
``ProcessPoolExecutor`` cannot be killed without killing the pool; a fresh
child per attempt can be terminated or killed on its own.

``_ProcessAttempt`` is a real :class:`concurrent.futures.Future`, so ``result``,
``exception``, ``add_done_callback``, ``concurrent.futures.wait``, and
``concurrent.futures.as_completed`` all work; done-callbacks run on the
supervisor thread.
"""

import concurrent.futures
import multiprocessing
import pickle
import threading
import time

from ._attempt import _AttemptClaim, _report_attempt
from ._policy import _non_negative, _positive_or_none, _validate_retries
from ._settlement import _finish_cancelled as _cancel_future
from ._settlement import normalise_exception

# A fresh interpreter per child: portable, and safe in a process that also runs
# threads, unlike the fork default on Linux.
_SPAWN = multiprocessing.get_context("spawn")

# Seconds a child gets to exit after SIGTERM before it gets SIGKILL, and to
# finish interpreter shutdown after it has sent its message.
_TERMINATE_GRACE = 0.2
_REAP_GRACE = 0.5


def _portable_exception(exc):
    """Return an ordinary, picklable exception for the trip home.

    The graph settlement rule turns a ``BaseException`` into an ordinary one,
    because a ``SystemExit`` from a child would end the caller. An exception
    that still cannot be pickled is replaced by one that names it, so the
    caller learns the type and message instead of getting a transport error.
    """
    exc = normalise_exception(exc)
    try:
        pickle.dumps(exc)
    except Exception:
        return pickle.PicklingError(
            f"{type(exc).__qualname__} was raised in the child but cannot cross a "
            f"process boundary: {exc!r}"
        )
    return exc


def _send(conn, message) -> None:
    """Send one message; a parent that is gone is not an error worth raising."""
    try:
        conn.send(message)
    except Exception:
        pass


def _child_entry(conn, fn, args, kwargs) -> None:
    """Child-process entry point: run ``fn`` and send exactly one message."""
    try:
        value = fn(*args, **kwargs)
    except BaseException as exc:
        _send(conn, ("error", _portable_exception(exc)))
        return
    try:
        conn.send(("ok", value))
    except Exception:
        _send(
            conn,
            (
                "error",
                pickle.PicklingError(
                    f"the result ({type(value).__qualname__}) cannot cross a process boundary"
                ),
            ),
        )


def _terminate(proc) -> None:
    """Stop ``proc``: SIGTERM, a short grace period, then SIGKILL."""
    try:
        proc.terminate()
    except (ProcessLookupError, OSError):
        pass
    proc.join(_TERMINATE_GRACE)
    if proc.is_alive():
        try:
            proc.kill()
        except (ProcessLookupError, OSError):
            pass
        proc.join()


class _ProcessAttempt(concurrent.futures.Future):
    """One callable in a child process, guarded by timeout, retries, and kill.

    Private engine for ``GraphFuture(process=True)``: run one bounded attempt
    per callable in a child process.

    Policy keywords (reserved names, keyword-only):

    - ``timeout`` — seconds one attempt may run before its child is killed;
      ``None`` means no limit. The limit applies per attempt.
    - ``retries`` — extra attempts after the first; ``0`` means one attempt.
    - ``retry_delay`` — seconds to wait between attempts.
    - ``on_attempt`` — optional callback invoked once per attempt as
      ``on_attempt(attempt, status, error, duration)``, where ``attempt`` is
      1-based, ``status`` is one of ``"ok"``, ``"error"``, ``"timeout"``, or
      ``"cancelled"``, ``error`` is the failure or ``None``, and ``duration``
      is monotonic seconds. An exception raised by the callback is swallowed.

    The first attempt starts immediately; ``fn`` and its arguments must be
    picklable. Every attempt failure — an exception, a timeout, a child that
    died without sending a result — is retried until the attempts are
    exhausted, and the last failure is what ``result()`` raises. A callable or
    argument that cannot be pickled is terminal, not retried, because no
    attempt could ever succeed.

    ``result(timeout=...)`` only bounds the caller's wait, as in the standard
    library; it does not kill. Use :meth:`kill` or :meth:`cancel` for that.
    ``cancel()`` and ``kill()`` both end the future as cancelled. A policy
    timeout raises :class:`TimeoutError`; the number of attempts started is
    available as ``attempts``. Every child is daemonic, so interpreter exit
    terminates a straggler.
    """

    def __init__(
        self, fn, *args, timeout=None, retries=0, retry_delay=0.0, on_attempt=None, **kwargs
    ):
        super().__init__()
        if not callable(fn):
            raise TypeError(f"fn must be callable, got {type(fn).__name__}")
        if on_attempt is not None and not callable(on_attempt):
            raise TypeError(f"on_attempt must be callable, got {type(on_attempt).__name__}")
        self._fn = fn
        self._args = args
        self._kwargs = kwargs
        self._timeout = _positive_or_none(timeout, "timeout")
        self._retries = _validate_retries(retries)
        self._retry_delay = _non_negative(retry_delay, "retry_delay")
        self._on_attempt = on_attempt
        self.attempts = 0
        self._cancel_event = threading.Event()
        self._proc = None
        self._proc_lock = threading.Lock()
        self._claim = _AttemptClaim()
        threading.Thread(target=self._supervise, name="graph-process-attempt", daemon=True).start()

    # ------------------------------------------------------------ #
    # Cancellation
    # ------------------------------------------------------------ #
    def cancel(self) -> bool:
        """Cancel the future; a running child is killed.

        Unlike a thread-backed future this one can stop work already started,
        so it returns ``True`` until the future is done and ends it cancelled.
        """
        if self.done():
            return False
        super().cancel()  # succeeds only while still pending; no child exists
        self.kill()
        return True

    def kill(self) -> None:
        """Kill the current child, if any; the future then ends cancelled."""
        self._cancel_event.set()
        claimed = self._claim.claim_cancellation()
        with self._proc_lock:
            proc = self._proc
        if proc is not None:
            _terminate(proc)
        if claimed is not None:
            attempt, started = claimed
            _report_attempt(
                self._on_attempt, attempt, "cancelled", None, time.monotonic() - started
            )

    # ------------------------------------------------------------ #
    # Supervision
    # ------------------------------------------------------------ #
    def _supervise(self) -> None:
        """Run the attempts on a helper thread and settle the future once."""
        try:
            if not self.set_running_or_notify_cancel():
                return  # cancelled while pending; nothing was started
            attempts = self._retries + 1
            for attempt in range(1, attempts + 1):
                if self._cancel_event.is_set():
                    self._finish_cancelled()
                    return
                self.attempts = attempt
                started = time.monotonic()
                self._claim.begin(attempt, started)
                kind, payload = self._run_attempt()
                duration = time.monotonic() - started
                finished = self._claim.finish()
                if finished is not None:
                    if kind == "ok":
                        status, error = "ok", None
                    elif kind in ("error", "fatal"):
                        status, error = "error", payload
                    elif kind == "timeout":
                        status, error = "timeout", payload
                    else:
                        status, error = "cancelled", None
                    _report_attempt(self._on_attempt, attempt, status, error, duration)
                if kind == "ok":
                    if self._cancel_event.is_set():
                        self._finish_cancelled()
                        return
                    try:
                        self.set_result(payload)
                    except concurrent.futures.InvalidStateError:
                        pass
                    return
                if kind == "cancelled" or self._cancel_event.is_set():
                    self._finish_cancelled()
                    return
                if kind == "fatal" or attempt == attempts:
                    try:
                        self.set_exception(payload)
                    except concurrent.futures.InvalidStateError:
                        pass
                    return
                if self._cancel_event.wait(self._retry_delay):
                    self._finish_cancelled()
                    return
        except BaseException as exc:  # a supervisor bug must not leave a hung future
            if not self.done():
                try:
                    self.set_exception(exc)
                except concurrent.futures.InvalidStateError:
                    pass

    def _finish_cancelled(self) -> None:
        """End a running future as cancelled, the transition ``Future`` lacks."""
        _cancel_future(self)

    def _run_attempt(self):
        """Run one attempt; return ``(kind, payload)``, never raising."""
        recv, send = _SPAWN.Pipe(duplex=False)
        proc = _SPAWN.Process(
            target=_child_entry,
            args=(send, self._fn, self._args, self._kwargs),
            daemon=True,
        )
        try:
            proc.start()
        except BaseException as exc:
            recv.close()
            send.close()
            return ("fatal", exc)  # deterministic: retrying cannot help
        send.close()  # the parent must not hold the child's end, or EOF never arrives
        with self._proc_lock:
            self._proc = proc
        try:
            if self._cancel_event.is_set():
                _terminate(proc)
                return ("cancelled", None)
            deadline = None if self._timeout is None else time.monotonic() + self._timeout
            while True:
                if self._cancel_event.is_set():
                    _terminate(proc)
                    return ("cancelled", None)
                remaining = None
                if deadline is not None:
                    remaining = max(deadline - time.monotonic(), 0.0)
                if not recv.poll(remaining):
                    _terminate(proc)
                    return ("timeout", self._timeout_error())
                try:
                    message = recv.recv()
                except EOFError:
                    if self._cancel_event.is_set():
                        _terminate(proc)
                        return ("cancelled", None)
                    code = proc.exitcode
                    _terminate(proc)
                    return (
                        "error",
                        ChildProcessError(f"child exited with code {code} before sending a result"),
                    )
                if self._cancel_event.is_set():
                    _terminate(proc)
                    return ("cancelled", None)
                proc.join(_REAP_GRACE)
                if proc.is_alive():
                    _terminate(proc)
                return message
        finally:
            recv.close()
            with self._proc_lock:
                if self._proc is proc:
                    self._proc = None

    def _timeout_error(self) -> TimeoutError:
        return TimeoutError(f"attempt {self.attempts} exceeded {self._timeout} s; child killed")
