"""The pool surface: bounded graph evaluation and returned-work resolution."""

import atexit
import concurrent.futures
import threading
import weakref

from ._internal.errors import BusyStepError
from ._internal.evaluation import Evaluation
from .recursive_future import RecursiveFuture
from .recursive_graph import validate

__all__ = ["BusyStepError", "Evaluation", "RecursivePool"]

LIVE_POOLS = weakref.WeakSet()


class RecursivePool:
    """Evaluate recursive dependency graphs with a bounded worker pool."""

    @staticmethod
    def _shutdown_live_pools():
        for pool in list(LIVE_POOLS):
            pool.close()

    def __init__(self, max_workers: int | None = 16):
        if max_workers is not None and (
            isinstance(max_workers, bool)
            or not isinstance(max_workers, int)
            or max_workers < 1
        ):
            raise ValueError(
                f"max_workers must be a positive integer or None, got {max_workers!r}"
            )
        self.max_workers = max_workers
        self._executor = None
        self._shutdown = False
        self._entered = False
        self._lock = threading.RLock()
        self._evaluations = weakref.WeakSet()
        LIVE_POOLS.add(self)

    def ensure_executor(self) -> None:
        with self._lock:
            if self._shutdown:
                return
            if self._executor is None:
                self._executor = concurrent.futures.ThreadPoolExecutor(
                    max_workers=self.max_workers, thread_name_prefix="graph-worker"
                )

    def __enter__(self):
        with self._lock:
            if self._entered:
                raise RuntimeError("RecursivePool.__enter__ called more than once")
            self._entered = True
            self._shutdown = False
            self.ensure_executor()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return None

    def close(self) -> None:
        with self._lock:
            if self._shutdown:
                return
            self._shutdown = True
            self._entered = True
            evaluations = list(self._evaluations)
            executor = self._executor
        for evaluation in evaluations:
            evaluation.cancel()
        if executor is not None:
            executor.shutdown(wait=True, cancel_futures=True)
            with self._lock:
                if self._executor is executor:
                    self._executor = None

    def _submit_worker(self, evaluation, entry) -> None:
        self.ensure_executor()
        unavailable = False
        error = None
        with self._lock:
            if self._shutdown:
                unavailable = True
            else:
                executor = self._executor
                if executor is None:
                    unavailable = True
                else:
                    try:
                        executor.submit(evaluation._run_entry, entry)
                    except BaseException as exc:
                        error = exc
        if unavailable:
            evaluation._submission_failed(entry)
        elif error is not None:
            evaluation._submission_failed(entry, error)

    def submit(self, graph_future: RecursiveFuture, *, force=False) -> Evaluation:
        """Start an evaluation for ``graph_future`` and return its handle."""
        if not isinstance(graph_future, RecursiveFuture):
            raise TypeError(
                f"graph_future must be a RecursiveFuture, got {type(graph_future).__name__}"
            )
        validate(graph_future)
        evaluation = Evaluation(self, graph_future, force=force)
        self._evaluations.add(evaluation)
        with self._lock:
            shutdown = self._shutdown
        if shutdown:
            evaluation._cancel_before_start()
            return evaluation
        evaluation._start()
        return evaluation

    def result(self, graph_future: RecursiveFuture, timeout=None, *, force=False):
        return self.submit(graph_future, force=force).result(timeout=timeout)


atexit.register(RecursivePool._shutdown_live_pools)
