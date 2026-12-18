"""Flow-private completion bridges and change notification."""

from __future__ import annotations

import concurrent.futures
import threading

from sequence_extensions.flow._internal.execution.bridge import (
    _CompletionTracker,
    _NodeBridge,
)


class _FakeEvaluation:
    """Minimal Evaluation-shaped handle for bridge tests."""

    def __init__(self):
        self._lock = threading.Lock()
        self._done = False
        self._cancelled = False
        self._value = None
        self._error = None
        self._callbacks = []

    def done(self):
        with self._lock:
            return self._done

    def cancelled(self):
        with self._lock:
            return self._cancelled

    def exception(self):
        with self._lock:
            return self._error

    def result(self):
        with self._lock:
            if self._cancelled:
                raise concurrent.futures.CancelledError()
            if self._error is not None:
                raise self._error
            return self._value

    def add_done_callback(self, callback):
        with self._lock:
            if not self._done:
                self._callbacks.append(callback)
                return
        callback(self)

    def complete(self, value):
        self._settle(value=value)

    def fail(self, error):
        self._settle(error=error)

    def cancel(self):
        self._settle(cancelled=True)

    def _settle(self, *, value=None, error=None, cancelled=False):
        with self._lock:
            if self._done:
                return False
            self._done = True
            self._value = value
            self._error = error
            self._cancelled = cancelled
            callbacks = list(self._callbacks)
            self._callbacks.clear()
        for callback in callbacks:
            callback(self)
        return True


class _FakePool:
    def __init__(self, evaluation=None, *, error=None):
        self.evaluation = evaluation
        self.error = error
        self.submitted = []

    def submit(self, future):
        self.submitted.append(future)
        if self.error is not None:
            raise self.error
        return self.evaluation


def _start_waiter(tracker, seen):
    result = {}
    thread = threading.Thread(
        target=lambda: result.setdefault("changed", tracker.wait_for_change(seen, timeout=2))
    )
    thread.start()
    return thread, result


def _assert_wakes(tracker, action):
    seen = tracker.version
    thread, result = _start_waiter(tracker, seen)
    action()
    thread.join(2)
    assert not thread.is_alive()
    assert result["changed"] is True


def test_completion_tracker_version_notify_and_timeout():
    tracker = _CompletionTracker()
    start = tracker.version
    assert tracker.wait_for_change(start, timeout=0) is False
    assert tracker.version == start
    tracker.notify()
    assert tracker.version == start + 1
    assert tracker.wait_for_change(start, timeout=1) is True


def test_completion_tracker_waits_wake_on_notify_register_completion_and_cancel():
    tracker = _CompletionTracker()
    _assert_wakes(tracker, tracker.notify)

    node = object()
    _assert_wakes(tracker, lambda: tracker.register(node))
    bridge = tracker.bridge_for(node)
    assert bridge is not None and tracker.completion_for(node) is bridge.completion

    future = concurrent.futures.Future()
    assert tracker.register(node, future) is bridge
    assert bridge.future is future
    assert tracker.bridge_for(object()) is None
    assert tracker.completion_for(object()) is None

    evaluation = _FakeEvaluation()
    bridge.submit(_FakePool(evaluation))
    _assert_wakes(tracker, lambda: evaluation.complete(5))
    assert bridge.completion.result() == 5

    cancel_node = object()
    cancel_future = concurrent.futures.Future()
    cancel_bridge = tracker.register(cancel_node, cancel_future)
    _assert_wakes(tracker, cancel_bridge.cancel)
    assert cancel_bridge.completion.cancelled()


def test_node_bridge_submit_is_idempotent_and_mirrors_success():
    tracker = _CompletionTracker()
    future = concurrent.futures.Future()
    bridge = _NodeBridge("leaf", future, tracker)
    evaluation = _FakeEvaluation()
    pool = _FakePool(evaluation)
    first = bridge.submit(pool)
    seen = tracker.version
    second = bridge.submit(pool)
    assert first is second is bridge.completion
    assert pool.submitted == [future]

    thread, result = _start_waiter(tracker, seen)
    evaluation.complete(42)
    thread.join(2)
    assert not thread.is_alive()
    assert result["changed"] is True
    assert first.done() and not first.cancelled() and first.result() == 42


def test_node_bridge_mirrors_error_and_cancel():
    tracker = _CompletionTracker()
    error_evaluation = _FakeEvaluation()
    error_bridge = _NodeBridge("error-leaf", concurrent.futures.Future(), tracker)
    error_bridge.submit(_FakePool(error_evaluation))
    failure = ValueError("bridge failure")
    error_evaluation.fail(failure)
    assert error_bridge.completion.done()
    assert not error_bridge.completion.cancelled()
    assert error_bridge.completion.exception() is failure

    cancel_evaluation = _FakeEvaluation()
    cancel_bridge = _NodeBridge("cancel-leaf", concurrent.futures.Future(), tracker)
    cancel_bridge.submit(_FakePool(cancel_evaluation))
    cancel_evaluation.cancel()
    assert cancel_bridge.completion.cancelled()


def test_node_bridge_dispatch_failure_settles_completion_and_cancels_future():
    tracker = _CompletionTracker()
    future = concurrent.futures.Future()
    bridge = _NodeBridge("leaf", future, tracker)
    failure = RuntimeError("dispatch broke")
    seen = tracker.version
    completion = bridge.submit(_FakePool(error=failure))
    assert completion.done() and not completion.cancelled()
    assert completion.exception() is failure
    assert future.cancelled()
    assert tracker.version > seen


def test_node_bridge_cancel_before_submit_does_not_dispatch():
    tracker = _CompletionTracker()
    future = concurrent.futures.Future()
    bridge = _NodeBridge("leaf", future, tracker)
    assert bridge.cancel() is True
    assert bridge.cancel() is False
    assert bridge.completion.cancelled() and future.cancelled()
    pool = _FakePool(_FakeEvaluation())
    assert bridge.submit(pool) is bridge.completion
    assert pool.submitted == []

    missing = _NodeBridge("missing", None, tracker)
    assert missing.submit(pool) is missing.completion
    assert missing.completion.cancelled()
    assert pool.submitted == []
