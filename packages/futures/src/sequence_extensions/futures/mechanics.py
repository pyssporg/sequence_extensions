"""Generic future mechanics: no policy, no run log, no run identity.

Every helper here is what a caller needs before a scheduling decision exists:
run one callable with a deadline, turn a raised exception into a value, settle a
future with a value or an exception at most once, forward one settlement into
another future, cancel what is still pending, read a nested structure of
futures, and wait for everything. Run
policy — attempts, backoff, verdicts, and the audit log — stays in ``flow``;
this module owns none of it.

It re-exports this package's settlement helpers — ``normalise_exception``
and ``settle_exception`` — so the reusable rule has one home: import them from
here, never from ``_internal``.  It imports the standard library plus that
rule and nothing from ``sequence_extensions.flow``, so either layer can adopt
it without inverting an edge.  ``settle_result`` stays a name of this module
and is not added to the package facade, because its receiver is a plain
``concurrent.futures.Future`` rather than a graph object.  This module owns
eleven names.
"""

import concurrent.futures
import functools
import threading
from collections.abc import Mapping
from dataclasses import dataclass

from ._internal import settlement
from ._internal.settlement import normalise_exception, settle_exception

__all__ = [
    "ErrorValue",
    "TimedRun",
    "cancel_pending",
    "errors_as_values",
    "forward_settlement",
    "normalise_exception",
    "resolve_containers",
    "run_with_timeout",
    "settle_exception",
    "settle_result",
    "wait_all_ignoring_errors",
]


@dataclass(frozen=True)
class ErrorValue:
    """A raised ``Exception`` converted to a plain, picklable value."""

    type: str
    message: str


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


def errors_as_values(fn, *, on_error=None):
    """Return a wrapper that turns a raised ``Exception`` into a returned value.

    A ``BaseException`` that is not an ``Exception`` (``SystemExit``,
    ``KeyboardInterrupt``) still propagates, matching the library's
    normalisation rule.  With ``on_error`` the value is ``on_error(exc)``;
    otherwise it is a small frozen, picklable :class:`ErrorValue`.  The
    wrapper keeps ``fn``'s visible name and metadata.
    """
    if not callable(fn):
        raise TypeError(f"fn must be callable, got {type(fn).__name__}")
    if on_error is not None and not callable(on_error):
        raise TypeError(f"on_error must be callable, got {type(on_error).__name__}")

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            if on_error is not None:
                return on_error(exc)
            return ErrorValue(type=type(exc).__name__, message=str(exc))

    return wrapper


def settle_result(future, value) -> bool:
    """Set ``future``'s result unless it is already done; report whether it landed.

    ``False`` when ``future.done()`` already holds — completed, failed, or
    cancelled — and ``True`` when the result was set now.  The shared
    settlement rule applies to a value as well: a future settles at most once,
    so a ``concurrent.futures.InvalidStateError`` from the cancellation race is
    swallowed and reported ``False``.  A value is not normalised — only an
    exception needs that — so this composes with :func:`settle_exception`
    rather than replacing it.
    """
    if future.done():
        return False
    try:
        future.set_result(value)
    except concurrent.futures.InvalidStateError:
        return False
    return True


def forward_settlement(source, target):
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
            settlement.settle_exception(target, exc)
            return
        settle_result(target, value)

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


def _default_resolve(value):
    """Resolve a leaf: a future's ``result()``, any other value unchanged."""
    if isinstance(value, concurrent.futures.Future):
        return value.result()
    return value


def resolve_containers(structure, *, resolve=None):
    """Rebuild ``structure`` with every non-container leaf passed to ``resolve``.

    ``resolve`` is called exactly once per leaf, in traversal order, and its
    exception propagates.  The default resolver returns
    ``concurrent.futures.Future.result()`` for a future and the value itself
    for anything else; ``GraphFuture`` is not a
    ``concurrent.futures.Future``, so it is not resolved by default.

    Containers keep their shape: ``list`` stays a list, ``tuple`` a tuple
    (a namedtuple, and a tuple subclass whose constructor accepts the item
    sequence, are rebuilt as their own type, else as a plain tuple), ``set``
    and ``frozenset`` keep their type, and any ``Mapping`` — including a
    non-dict one such as ``MappingProxyType`` — becomes a plain ``dict``.
    Values are walked and keys are not: a dict key is never passed to
    ``resolve``.

    Traversal order is deterministic for mappings (insertion order) and
    sequences (item order).  A set or frozenset has no meaningful iteration
    order, so which leaf ``resolve`` sees first there is unspecified and must
    not be relied on; only the resulting set's membership is defined.
    """
    if resolve is None:
        resolve = _default_resolve
    return _collect(structure, resolve)


def _collect(value, resolve):
    """Walk one ``value``: containers rebuilt, leaves resolved once."""
    if isinstance(value, Mapping):
        return {key: _collect(item, resolve) for key, item in value.items()}
    if isinstance(value, list):
        return [_collect(item, resolve) for item in value]
    if isinstance(value, tuple):
        items = [_collect(item, resolve) for item in value]
        if hasattr(value, "_fields"):
            return type(value)(*items)
        try:
            return type(value)(items)
        except Exception:
            return tuple(items)
    if isinstance(value, (set, frozenset)):
        return type(value)(_collect(item, resolve) for item in value)
    return resolve(value)


def wait_all_ignoring_errors(futures) -> None:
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
