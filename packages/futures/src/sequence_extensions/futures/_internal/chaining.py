"""Forward asynchronously produced outcomes into a node's future."""

import concurrent.futures

from .settlement import Settlement


class Chaining:
    """Settle a node with exactly what its body produced.

    Returned futures are recorded for shape snapshots and pool resolution but
    are not scheduled, awaited, or rejected here.
    """

    @staticmethod
    def complete_result(node, result, *, epoch=None) -> None:
        """Set the exact body result on ``node`` (recording a returned edge)."""
        from ..node import GraphFuture

        try:
            with node._lock:
                if epoch is not None and epoch != node._epoch:
                    return
                if isinstance(result, GraphFuture):
                    node._returned_future = result
                    node._returned_epoch = result._epoch
                future = node.future
            try:
                future.set_result(result)
            except concurrent.futures.InvalidStateError:
                # Cancelled at pool exit while the body ran to
                # completion — the completion is discarded.
                pass
        except BaseException as e:
            node.settle_exception(e, epoch=epoch)

    @staticmethod
    def forward_result(node, inner_future, *, epoch=None) -> None:
        """Copy a chained future's result into ``node``'s future."""
        try:
            if epoch is None:
                future = node.future
            else:
                with node._lock:
                    if epoch != node._epoch:
                        return
                    future = node.future
            try:
                future.set_result(inner_future.result())
            except concurrent.futures.InvalidStateError:
                pass
        except BaseException as e:
            node.settle_exception(e, epoch=epoch)

    @staticmethod
    def forward_process(node, process_attempt, *, epoch=None) -> None:
        """Copy a process attempt's outcome into ``node``'s future."""
        with node._lock:
            if epoch is not None and epoch != node._epoch:
                return
            if node._active_process is process_attempt:
                node._active_process = None
            future = node.future
        if process_attempt.cancelled():
            Settlement.finish_cancelled(future)
            return
        try:
            value = process_attempt.result()
        except BaseException as e:
            node.settle_exception(e, epoch=epoch)
        else:
            try:
                future.set_result(value)
            except concurrent.futures.InvalidStateError:
                pass
