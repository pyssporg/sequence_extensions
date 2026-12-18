"""Flow-private per-node completion bridges and change notification."""

from __future__ import annotations

import concurrent.futures
import threading


class _CompletionTracker:
    """Own node bridges and notify waiters on every completion-state change."""

    def __init__(self):
        self._lock = threading.RLock()
        self._condition = threading.Condition()
        self._version = 0
        self._bridges = {}

    @property
    def version(self):
        with self._condition:
            return self._version

    def notify(self):
        with self._condition:
            self._version += 1
            self._condition.notify_all()

    def wait_for_change(self, version, timeout=None):
        with self._condition:
            while self._version == version:
                if not self._condition.wait(timeout):
                    return False
            return True

    def register(self, node, future=None):
        with self._lock:
            bridge = self._bridges.get(node)
            changed = False
            if bridge is None:
                bridge = _NodeBridge(node, future, self)
                self._bridges[node] = bridge
                changed = True
            elif future is not None and bridge.future is None:
                changed = bridge.attach_future(future)
        if changed:
            self.notify()
        return bridge

    def bridge_for(self, node):
        with self._lock:
            return self._bridges.get(node)

    def completion_for(self, node):
        bridge = self.bridge_for(node)
        return None if bridge is None else bridge.completion


class _NodeBridge:
    """One node's flow-owned completion future over an optional Evaluation."""

    def __init__(self, node, future, tracker):
        self.node = node
        self.future = future
        self.tracker = tracker
        self._lock = threading.RLock()
        self.completion = concurrent.futures.Future()
        self.evaluation = None
        self._submitted = False

    def attach_future(self, future):
        with self._lock:
            if self.future is not None:
                return False
            self.future = future
            return True

    def submit(self, pool):
        evaluation = None
        with self._lock:
            if self._submitted:
                return self.completion
            self._submitted = True
            if not self.completion.done():
                future = self.future
                if future is None or future.cancelled():
                    self.completion.cancel()
                else:
                    try:
                        evaluation = pool.submit(future)
                    except Exception as exc:
                        try:
                            future.cancel()
                        except Exception:
                            pass
                        if not self.completion.done():
                            self.completion.set_exception(exc)
                    else:
                        self.evaluation = evaluation
        if evaluation is not None:
            try:
                evaluation.add_done_callback(self._mirror)
            except BaseException as exc:
                with self._lock:
                    if not self.completion.done():
                        self.completion.set_exception(exc)
        self.tracker.notify()
        return self.completion

    def _mirror(self, evaluation):
        changed = False
        with self._lock:
            completion = self.completion
            if not completion.done():
                changed = True
                if evaluation.cancelled():
                    completion.cancel()
                else:
                    try:
                        error = evaluation.exception()
                    except BaseException as exc:
                        completion.set_exception(exc)
                    else:
                        if error is not None:
                            completion.set_exception(error)
                        else:
                            try:
                                value = evaluation.result()
                            except BaseException as exc:
                                completion.set_exception(exc)
                            else:
                                completion.set_result(value)
        if changed:
            self.tracker.notify()

    def cancel(self):
        changed = False
        with self._lock:
            if not self.completion.done():
                changed = True
                future = self.future
                if future is not None and not future.done():
                    try:
                        future.cancel()
                    except Exception:
                        pass
                self.completion.cancel()
        if changed:
            self.tracker.notify()
        return changed
