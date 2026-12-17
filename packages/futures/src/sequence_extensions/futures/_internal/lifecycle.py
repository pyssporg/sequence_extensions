"""Node lifecycle hooks: start, error, and end notifications that always stay safe."""


class Lifecycle:
    """Fire node lifecycle hooks, swallowing hook exceptions."""

    @staticmethod
    def fire(node, callback, *args) -> None:
        """Invoke a lifecycle hook; its exception is swallowed."""
        if callback is None:
            return
        try:
            callback(node, *args)
        except BaseException:
            pass

    @staticmethod
    def start(node) -> None:
        """Fire ``on_start`` for a node whose body is about to run."""
        Lifecycle.fire(node, node._on_start)

    @staticmethod
    def end(node, inner_future) -> None:
        """Fire ``on_error`` (on failure) and ``on_end`` once at settlement."""
        error = None
        if not inner_future.cancelled():
            error = inner_future.exception()
        if error is not None:
            Lifecycle.fire(node, node._on_error, error)
        Lifecycle.fire(node, node._on_end)
