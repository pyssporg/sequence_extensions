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

``ProcessAttempt`` is a real :class:`concurrent.futures.Future`, so ``result``,
``exception``, ``add_done_callback``, ``concurrent.futures.wait``, and
``concurrent.futures.as_completed`` all work; done-callbacks run on the
supervisor thread.
"""

import concurrent.futures
import threading
import time
from functools import partial

from ..policy import AttemptPolicy
from .attempt import Attempt, AttemptClaim
from .child import REAP_GRACE, SPAWN, ChildProcess
from .settlement import Settlement


class ProcessAttempt(concurrent.futures.Future):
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

    @staticmethod
    def node_body(fn, *args, **kwargs):
        """Process-mode wrapper: reject a future return with a clear ``TypeError``."""
        from ..node import GraphFuture

        result = fn(*args, **kwargs)
        if isinstance(result, (GraphFuture, concurrent.futures.Future)):
            raise TypeError(
                "a node body run in process mode must return a picklable value, not a future"
            )
        return result

    @staticmethod
    def start(node, args, kwargs, *, epoch=None):
        """Start a ``ProcessAttempt`` for ``node`` and wire its outcome back."""
        from .chaining import Chaining

        if node._cancel_event.is_set() or node.future.done():
            return
        if epoch is not None and epoch != node._epoch:
            return
        process_attempt = ProcessAttempt(
            partial(ProcessAttempt.node_body, node.function, *args, **kwargs),
            timeout=node._timeout,
            retries=node._retries,
            retry_delay=node._retry_delay,
            on_attempt=node._on_attempt,
        )
        with node._lock:
            if (
                (epoch is not None and epoch != node._epoch)
                or node._cancel_event.is_set()
                or node.future.done()
            ):
                cancel_early = True
            else:
                node._active_process = process_attempt
                cancel_early = False
        if cancel_early:
            process_attempt.cancel()
            return
        process_attempt.add_done_callback(
            partial(Chaining.forward_process, node, epoch=epoch)
        )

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
        self._timeout = AttemptPolicy.positive_or_none(timeout, "timeout")
        self._retries = AttemptPolicy.validate_retries(retries)
        self._retry_delay = AttemptPolicy.non_negative(retry_delay, "retry_delay")
        self._on_attempt = on_attempt
        self.attempts = 0
        self._cancel_event = threading.Event()
        self._proc = None
        self._proc_lock = threading.Lock()
        self._claim = AttemptClaim()
        threading.Thread(target=self.supervise, name="graph-process-attempt", daemon=True).start()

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
            ChildProcess.terminate(proc)
        if claimed is not None:
            attempt, started = claimed
            Attempt.report_attempt(
                self._on_attempt, attempt, "cancelled", None, time.monotonic() - started
            )

    # ------------------------------------------------------------ #
    # Supervision
    # ------------------------------------------------------------ #
    def supervise(self) -> None:
        """Run the attempts on a helper thread and settle the future once."""
        try:
            if not self.set_running_or_notify_cancel():
                return  # cancelled while pending; nothing was started
            self.run_attempts()
        except BaseException as exc:  # a supervisor bug must not leave a hung future
            self.settle_failure(exc)

    def run_attempts(self) -> None:
        """Attempt loop: run one attempt at a time until a settlement."""
        total = self._retries + 1
        for attempt in range(1, total + 1):
            if self._cancel_event.is_set():
                self.finish_cancelled()
                return
            outcome = self.attempt_once(attempt)
            if self.handle_outcome(outcome, attempt, total):
                return

    def attempt_once(self, attempt):
        """Run attempt number ``attempt`` and report its outcome once."""
        self.attempts = attempt
        started = time.monotonic()
        self._claim.begin(attempt, started)
        kind, payload = self.run_attempt()
        self.report_outcome(attempt, kind, payload, time.monotonic() - started)
        return kind, payload

    def report_outcome(self, attempt, kind, payload, duration) -> None:
        """Report a finished attempt through ``on_attempt`` when still ours."""
        if self._claim.finish() is None:
            return
        status, error = self.status_of(kind, payload)
        Attempt.report_attempt(self._on_attempt, attempt, status, error, duration)

    @staticmethod
    def status_of(kind, payload):
        """Map an attempt outcome kind to its ``(status, error)`` report pair."""
        if kind == "ok":
            return "ok", None
        if kind in ("error", "fatal"):
            return "error", payload
        if kind == "timeout":
            return "timeout", payload
        return "cancelled", None

    def handle_outcome(self, outcome, attempt, total) -> bool:
        """Act on one attempt outcome; return ``True`` when the future is done."""
        kind, payload = outcome
        if kind == "ok":
            if self._cancel_event.is_set():
                self.finish_cancelled()
            else:
                self.set_result_safely(payload)
            return True
        if kind == "cancelled" or self._cancel_event.is_set():
            self.finish_cancelled()
            return True
        if kind == "fatal" or attempt == total:
            self.settle_failure(payload)
            return True
        if self._cancel_event.wait(self._retry_delay):
            self.finish_cancelled()
            return True
        return False

    def set_result_safely(self, value) -> None:
        """Set the result unless the future was settled concurrently."""
        try:
            self.set_result(value)
        except concurrent.futures.InvalidStateError:
            pass

    def settle_failure(self, exc) -> None:
        """Set the failure unless the future is already settled."""
        if self.done():
            return
        try:
            self.set_exception(exc)
        except concurrent.futures.InvalidStateError:
            pass

    def finish_cancelled(self) -> None:
        """End a running future as cancelled, the transition ``Future`` lacks."""
        Settlement.finish_cancelled(self)

    def run_attempt(self):
        """Run one attempt; return ``(kind, payload)``, never raising."""
        recv, sender = SPAWN.Pipe(duplex=False)
        proc = SPAWN.Process(
            target=ChildProcess.child_entry,
            args=(sender, self._fn, self._args, self._kwargs),
            daemon=True,
        )
        try:
            proc.start()
        except BaseException as exc:
            recv.close()
            sender.close()
            return ("fatal", exc)  # deterministic: retrying cannot help
        sender.close()  # the parent must not hold the child's end, or EOF never arrives
        with self._proc_lock:
            self._proc = proc
        try:
            return self.watch_child(proc, recv)
        finally:
            recv.close()
            with self._proc_lock:
                if self._proc is proc:
                    self._proc = None

    def watch_child(self, proc, recv):
        """Wait for the child's message, the deadline, or a cancel."""
        deadline = None if self._timeout is None else time.monotonic() + self._timeout
        while True:
            if self._cancel_event.is_set():
                ChildProcess.terminate(proc)
                return ("cancelled", None)
            remaining = None if deadline is None else max(deadline - time.monotonic(), 0.0)
            if not recv.poll(remaining):
                ChildProcess.terminate(proc)
                return ("timeout", self.timeout_error())
            try:
                message = recv.recv()
            except EOFError:
                if self._cancel_event.is_set():
                    ChildProcess.terminate(proc)
                    return ("cancelled", None)
                code = proc.exitcode
                ChildProcess.terminate(proc)
                return (
                    "error",
                    ChildProcessError(f"child exited with code {code} before sending a result"),
                )
            if self._cancel_event.is_set():
                ChildProcess.terminate(proc)
                return ("cancelled", None)
            self.reap_child(proc)
            return message

    def reap_child(self, proc) -> None:
        """Let a child that sent its message exit; stop it if it hangs."""
        proc.join(REAP_GRACE)
        if proc.is_alive():
            ChildProcess.terminate(proc)

    def timeout_error(self) -> TimeoutError:
        return TimeoutError(f"attempt {self.attempts} exceeded {self._timeout} s; child killed")
