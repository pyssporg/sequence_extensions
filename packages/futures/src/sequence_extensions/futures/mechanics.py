"""Generic future mechanics: no policy, no run log, no run identity.

Every helper here is what a caller needs before a scheduling decision exists:
run one callable with a deadline, turn a raised exception into a value, settle a
future with a value or an exception at most once, forward one settlement into
another future, cancel what is still pending, read a nested structure of
futures, and wait for everything.  Run policy — attempts, backoff, verdicts,
and the audit log — stays in ``flow``; this module owns none of it.

It is the public module path for the mechanics: the implementations live in the
``_internal`` modules (``timeout``, ``errors_as_values``, ``settlement``,
``containers``, ``fanout``) and this module re-exports their eleven public
names — including the settlement rule itself (``normalise_exception``,
``settle_exception``), so the reusable rule has exactly one importable home.
Import from here, never from ``_internal``.  It imports the standard library
plus that rule and nothing from ``sequence_extensions.flow``, so either layer
can adopt it without inverting an edge.  ``settle_result`` stays a name of
this module and is not added to the package facade, because its receiver is a
plain ``concurrent.futures.Future`` rather than a graph object.
"""

from ._internal.containers import resolve_containers
from ._internal.errors_as_values import ErrorValue, errors_as_values
from ._internal.fanout import cancel_pending, wait_all_ignoring_errors
from ._internal.settlement import (
    forward_settlement,
    normalise_exception,
    settle_exception,
    settle_result,
)
from ._internal.timeout import TimedRun, run_with_timeout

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
