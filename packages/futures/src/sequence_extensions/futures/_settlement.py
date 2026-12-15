"""Exception normalisation and future settlement."""

import concurrent.futures
import concurrent.futures._base

_PENDING = concurrent.futures._base.PENDING
_RUNNING = concurrent.futures._base.RUNNING
_CANCELLED_AND_NOTIFIED = concurrent.futures._base.CANCELLED_AND_NOTIFIED


def _finish_cancelled(future) -> bool:
    """Force a pending or running future to cancelled, invoking callbacks once.

    The public ``Future.cancel()`` refuses while the state is RUNNING, which is
    exactly the transition a process or a graph worker needs when work already
    started is stopped.  A future already settled or cancelled is left alone.
    """
    with future._condition:
        if future._state not in (_PENDING, _RUNNING):
            return False
        future._state = _CANCELLED_AND_NOTIFIED
        future._condition.notify_all()
    future._invoke_callbacks()
    return True


def normalise_exception(exc) -> Exception:
    """Return ``exc`` when it is an :class:`Exception`, else wrap it.

    A worker thread cannot propagate a ``BaseException`` (``SystemExit``,
    ``KeyboardInterrupt``) to the caller: the executor swallows it and a
    dependent node would wait forever.  Wrapping keeps every settlement an
    ordinary exception, with the original type named in the message.  This is
    the engine-wide rule shared with the flow attempt loop, so it is public on
    purpose.
    """
    if isinstance(exc, Exception):
        return exc
    return RuntimeError(f"{type(exc).__qualname__}: {exc}")


def settle_exception(future, exc) -> None:
    """Settle ``future`` with ``exc`` unless it is already done.

    A completed or cancelled future cannot be settled again, and
    cancellation winning the race is not an error, so
    ``concurrent.futures.InvalidStateError`` is swallowed.  A
    ``BaseException`` is normalised to an ordinary exception first.  This is
    the engine-wide rule shared with the flow attempt loop, so it is public on
    purpose.
    """
    if future.done():
        return
    try:
        future.set_exception(normalise_exception(exc))
    except concurrent.futures.InvalidStateError:
        pass
