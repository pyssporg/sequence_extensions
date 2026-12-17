"""Forward asynchronously produced outcomes into a node's future."""

import concurrent.futures
from functools import partial

from .errors import UnboundNodeError
from .settlement import Settlement


class Chaining:
    """Chain returned futures and process outcomes onto a node's future."""

    @staticmethod
    def complete_result(node, result) -> None:
        """Chain a returned future or set a plain result on ``node``."""
        from ..node import GraphFuture

        try:
            if isinstance(result, GraphFuture):
                with node._lock:
                    node._returned_future = result
                if node._chain_handler is None:
                    raise UnboundNodeError(
                        "a node that returns a GraphFuture must be bound to a GraphPool"
                    )
                # The handler binds the inner graph for this evaluator; the
                # node only signals the returned future and forwards its result.
                node._chain_handler(node, result)
                result.future.add_done_callback(partial(Chaining.forward_result, node))
            elif isinstance(result, concurrent.futures.Future):
                # A node may return a plain future (e.g. a deferred flow
                # attempt). No worker waits: the callback forwards its result.
                result.add_done_callback(partial(Chaining.forward_result, node))
            else:
                try:
                    node.future.set_result(result)
                except concurrent.futures.InvalidStateError:
                    # Cancelled at pool exit while the body ran to
                    # completion — the completion is discarded.
                    pass
        except BaseException as e:
            node.settle_exception(e)

    @staticmethod
    def forward_result(node, inner_future) -> None:
        """Copy a chained future's result into ``node``'s future."""
        try:
            try:
                node.future.set_result(inner_future.result())
            except concurrent.futures.InvalidStateError:
                pass
        except BaseException as e:
            node.settle_exception(e)

    @staticmethod
    def forward_process(node, process_attempt) -> None:
        """Copy a process attempt's outcome into ``node``'s future."""
        with node._lock:
            if node._active_process is process_attempt:
                node._active_process = None
        if process_attempt.cancelled():
            Settlement.finish_cancelled(node.future)
            return
        try:
            value = process_attempt.result()
        except BaseException as e:
            node.settle_exception(e)
        else:
            try:
                node.future.set_result(value)
            except concurrent.futures.InvalidStateError:
                pass
