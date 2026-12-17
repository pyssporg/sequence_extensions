"""Error types raised by the dependency-graph substrate."""


class CycleError(ValueError):
    """The declared dependency graph is cyclic, so it can never finish.

    Raised when a node is reached again while it is still being visited.
    Subclasses ``ValueError``, so a handler written against the builtin
    still catches it.
    """


class AlreadyBoundError(ValueError):
    """A node reachable from a bind already belongs to a different pool.

    A node is scheduled by exactly one pool; this is what lets pools of
    concurrent flows share a process without interfering.  Subclasses
    ``ValueError``.
    """


class UnboundNodeError(RuntimeError):
    """A node's result was requested before any pool bound it.

    Subclasses ``RuntimeError``; bind the node with ``pool.bind(graph_future)``
    or evaluate it with ``pool.result(graph_future)`` first.
    """
