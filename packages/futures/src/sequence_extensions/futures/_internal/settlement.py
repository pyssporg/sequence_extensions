"""Exception normalisation and future settlement."""

import concurrent.futures
import concurrent.futures._base

PENDING = concurrent.futures._base.PENDING
RUNNING = concurrent.futures._base.RUNNING
CANCELLED_AND_NOTIFIED = concurrent.futures._base.CANCELLED_AND_NOTIFIED


class Settlement:
    """Exception normalisation and once-only future settlement."""

    @staticmethod
    def finish_cancelled(future) -> bool:
        """Force a pending or running future to cancelled, invoking callbacks once.

        The public ``Future.cancel()`` refuses while the state is RUNNING, which is
        exactly the transition a process or a graph worker needs when work already
        started is stopped.  A future already settled or cancelled is left alone.
        """
        with future._condition:
            if future._state not in (PENDING, RUNNING):
                return False
            future._state = CANCELLED_AND_NOTIFIED
            future._condition.notify_all()
        future._invoke_callbacks()
        return True

    @staticmethod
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

    @staticmethod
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
            future.set_exception(Settlement.normalise_exception(exc))
        except concurrent.futures.InvalidStateError:
            pass

    @staticmethod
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

    @staticmethod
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
                Settlement.settle_exception(target, exc)
                return
            Settlement.settle_result(target, value)

        source.add_done_callback(forward)
        return target


# Identity tests and the public mechanics path compare module-level names
# against the static-method definitions.
normalise_exception = Settlement.normalise_exception
settle_exception = Settlement.settle_exception
