"""Forward asynchronously produced outcomes into a node's future."""

import concurrent.futures
from functools import partial

from .settlement import Settlement


class Chaining:
    """Chain returned futures and process outcomes onto a node's future."""

    @staticmethod
    def complete_result(node, result, *, epoch=None) -> None:
        """Chain a returned future or set a plain result on ``node``."""
        from ..node import GraphFuture

        try:
            if isinstance(result, GraphFuture):
                with node._lock:
                    if epoch is not None and epoch != node._epoch:
                        return
                    node._returned_future = result
                    handler = node._chain_handler
                if handler is None:
                    raise RuntimeError(
                        "a node that returns a GraphFuture needs a GraphPool; "
                        "evaluate it with pool.result(graph_future) or run()"
                    )
                # The transient handler starts the inner graph in the same
                # pool; the node only signals the returned future and forwards
                # its result.
                handler(node, result)
                with node._lock:
                    if epoch is not None and epoch != node._epoch:
                        return
                    node._returned_future = result
                    node._returned_epoch = result._epoch
                    inner_future = result.future
                inner_future.add_done_callback(
                    partial(Chaining.forward_result, node, epoch=epoch)
                )
            elif isinstance(result, concurrent.futures.Future):
                # A node may return a plain future (e.g. a deferred flow
                # attempt). No worker waits: the callback forwards its result.
                result.add_done_callback(
                    partial(Chaining.forward_result, node, epoch=epoch)
                )
            else:
                if epoch is None:
                    future = node.future
                else:
                    with node._lock:
                        if epoch != node._epoch:
                            return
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
