"""Error types raised by the dependency-graph substrate."""


class CycleError(ValueError):
    """The declared dependency graph is cyclic, so it can never finish.

    Raised when a node is reached again while it is still being visited.
    Subclasses ``ValueError``, so a handler written against the builtin
    still catches it.
    """
