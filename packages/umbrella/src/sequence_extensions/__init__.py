"""sequence_extensions: sequence helpers, a futures library, and a flow engine.

One distribution, four sections:

* :mod:`sequence_extensions.ext` — higher-order helpers for lists, dicts,
  and generators.
 * :mod:`sequence_extensions.futures` — the futures library: the
   dependency-graph future/pool plus the process-attempt engine.

* :mod:`sequence_extensions.flow` — the flow engine: ``@node``, ``gather``,
  ``FlowGraph``, ``FlowNode``, ``FlowExecutor``, ``Run``, and ``RunLog``.
  Import it as its own package.
* :mod:`sequence_extensions.flow_runner` — the headless run API and CLI; the
  optional GUI (``seq_ext_gui``, ``gui`` extra) sits behind that boundary.

This package root is the facade for the two config-free sections: ``ext`` and
``futures`` are re-exported here; ``flow`` is imported from its own package.
"""

from sequence_extensions.ext import KeyValueTuple, dict_ext, gen_ext, list_ext
from sequence_extensions.futures import (
    AttemptPolicy,
    GraphFuture,
    GraphPool,
    graph_future,
)

__version__ = "4.0.0"

__all__ = [
    "AttemptPolicy",
    "GraphFuture",
    "GraphPool",
    "KeyValueTuple",
    "dict_ext",
    "gen_ext",
    "graph_future",
    "list_ext",
]
