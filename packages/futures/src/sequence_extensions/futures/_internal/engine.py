"""Shared step execution: one attempt loop for thread and process backends."""

import threading
import time
from multiprocessing.reduction import ForkingPickler

from .attempt import Attempt, AttemptClaim
from .child import REAP_GRACE, SPAWN, ChildProcess
from .outcome import normalise_exception
from .timeout import TimedRun


class Execution:
    """One in-flight execution of a step at a particular node generation."""

    def __init__(self, step, *, policy):
        self.step = step
        self.policy = policy
        self.cancel_event = threading.Event()
        self.claim = AttemptClaim()
        self._lock = threading.Lock()
        self._process = None
        self._started = False
        self._starting = False
        self._lifecycle_done = False
        self._lifecycle_error = None
        self._end_delivered = False
        self._physical = 0
        self._loop_done = False
        self._idle_callback = None
        self._idle_notified = False

    def fire_start(self) -> bool:
        """Atomically admit body work unless cancellation already won."""
        with self._lock:
            if self._started or self.cancel_event.is_set():
                return False
            self._started = True
            self._starting = True
        self.step.fire_start()
        with self._lock:
            self._starting = False
            if self._end_delivered or not self._lifecycle_done:
                return True
            self._end_delivered = True
            error = self._lifecycle_error
        self.step.fire_end(error)
        return True

    def finish_lifecycle(self, error=None) -> None:
        with self._lock:
            if self._lifecycle_done:
                return
            self._lifecycle_done = True
            self._lifecycle_error = error
            if not self._started or self._starting or self._end_delivered:
                return
            self._end_delivered = True
        self.step.fire_end(error)

    def start_process(self, proc) -> bool:
        """Spawn and register atomically with cancellation."""
        with self._lock:
            if self.cancel_event.is_set():
                return False
            proc.start()
            self._process = proc
            return True

    def clear_process(self, proc) -> None:
        with self._lock:
            if self._process is proc:
                self._process = None

    def request_cancel(self):
        """Commit cancellation intent and return the registered child, if any."""
        with self._lock:
            self.cancel_event.set()
            return self._process

    def complete_cancel(self, proc) -> None:
        """Reap the captured child and balance logical observations."""
        if proc is not None:
            ChildProcess.terminate(proc)
        claimed = self.claim.claim_cancellation()
        if claimed is not None:
            attempt, started = claimed
            Attempt.report_attempt(
                self.policy.on_attempt,
                attempt,
                "cancelled",
                None,
                time.monotonic() - started,
            )
        self.finish_lifecycle(None)

    def set_idle_callback(self, callback) -> None:
        with self._lock:
            self._idle_callback = callback
            ready = self._idle_ready_locked()
        if ready is not None:
            ready()

    def _idle_ready_locked(self):
        if (
            self._idle_callback is not None
            and self._loop_done
            and self._physical == 0
            and not self._idle_notified
        ):
            self._idle_notified = True
            return self._idle_callback
        return None

    def physical_enter(self) -> None:
        with self._lock:
            self._physical += 1

    def physical_leave(self) -> None:
        with self._lock:
            self._physical -= 1
            ready = self._idle_ready_locked()
        if ready is not None:
            ready()

    def finish_attempt_loop(self) -> None:
        with self._lock:
            self._loop_done = True
            ready = self._idle_ready_locked()
        if ready is not None:
            ready()


def _report(callback, attempt, status, error, duration) -> None:
    Attempt.report_attempt(callback, attempt, status, error, duration)


def _thread_attempt(step, execution, args, kwargs, policy, attempt_number):
    if policy.timeout is not None:
        execution.physical_enter()
        try:
            outcome = TimedRun.run_with_timeout(
                lambda: step.function(*args, **kwargs),
                policy.timeout,
                thread_name="graph-attempt",
                on_exit=execution.physical_leave,
            )
        except BaseException:
            execution.physical_leave()
            raise
        if outcome.timed_out:
            return (
                "timeout",
                TimeoutError(f"attempt {attempt_number} exceeded {policy.timeout} s"),
                None,
            )
        if outcome.error is not None:
            return "error", outcome.error, None
        return "ok", None, outcome.value
    try:
        value = step.function(*args, **kwargs)
    except BaseException as exc:
        return "error", exc, None
    return "ok", None, value


def _process_attempt(step, execution, args, kwargs, policy, attempt_number):
    # Caller reduction may reenter cancel(); keep it outside execution._lock.
    try:
        payload = bytes(ForkingPickler.dumps((step.function, args, kwargs)))
    except BaseException as exc:
        return "error", exc, None
    recv, sender = SPAWN.Pipe(duplex=False)
    proc = SPAWN.Process(
        target=ChildProcess.child_entry,
        args=(sender, payload),
        # Non-daemonic so a step body (e.g. a grid sweep) may spawn its own pool.
        daemon=False,
    )
    try:
        started = execution.start_process(proc)
    except BaseException as exc:
        recv.close()
        sender.close()
        return "error", exc, None
    sender.close()
    if not started:
        recv.close()
        return "cancelled", None, None
    try:
        deadline = None if policy.timeout is None else time.monotonic() + policy.timeout
        while True:
            if execution.cancel_event.is_set():
                ChildProcess.terminate(proc)
                return "cancelled", None, None
            remaining = None if deadline is None else max(deadline - time.monotonic(), 0.0)
            if not recv.poll(remaining):
                ChildProcess.terminate(proc)
                return (
                    "timeout",
                    TimeoutError(
                        f"attempt {attempt_number} exceeded {policy.timeout} s; child killed"
                    ),
                    None,
                )
            try:
                message = recv.recv()
            except EOFError:
                if execution.cancel_event.is_set():
                    ChildProcess.terminate(proc)
                    return "cancelled", None, None
                code = proc.exitcode
                ChildProcess.terminate(proc)
                return (
                    "error",
                    ChildProcessError(
                        f"child exited with code {code} before sending a result"
                    ),
                    None,
                )
            if execution.cancel_event.is_set():
                ChildProcess.terminate(proc)
                return "cancelled", None, None
            proc.join(REAP_GRACE)
            if proc.is_alive():
                ChildProcess.terminate(proc)
            kind, payload = message
            if kind == "ok":
                return "ok", None, payload
            return "error", payload, None
    finally:
        execution.clear_process(proc)
        recv.close()


def run_attempts(step, execution, raw, generation, args, kwargs) -> None:
    """Run one step's attempts and settle its raw outcome; never raises."""
    policy = execution.policy
    total = policy.retries + 1
    process = step.process
    try:
        for attempt in range(1, total + 1):
            if execution.cancel_event.is_set() or raw.done():
                execution.finish_lifecycle(None)
                return
            started = time.monotonic()
            execution.claim.begin(attempt, started)
            raw.set_running()
            if process:
                status, error, value = _process_attempt(
                    step, execution, args, kwargs, policy, attempt
                )
            else:
                status, error, value = _thread_attempt(
                    step, execution, args, kwargs, policy, attempt
                )
            duration = time.monotonic() - started
            finished = execution.claim.finish()
            cancelled = execution.cancel_event.is_set()
            if finished is not None:
                attempt_number, _ = finished
                if cancelled:
                    _report(policy.on_attempt, attempt_number, "cancelled", None, duration)
                else:
                    _report(policy.on_attempt, attempt_number, status, error, duration)
            if cancelled or raw.done():
                execution.finish_lifecycle(None)
                return
            if status == "ok":
                try:
                    step.settle_result(raw, generation, value)
                finally:
                    execution.finish_lifecycle(None)
                return
            if attempt == total:
                error = normalise_exception(error)
                try:
                    step.settle_failure(raw, generation, error)
                finally:
                    execution.finish_lifecycle(error)
                return
            if policy.retry_delay and execution.cancel_event.wait(policy.retry_delay):
                execution.finish_lifecycle(None)
                return
    except BaseException as exc:
        if raw.done():
            raise
        exc = normalise_exception(exc)
        try:
            step.settle_failure(raw, generation, exc)
        finally:
            execution.finish_lifecycle(exc)
