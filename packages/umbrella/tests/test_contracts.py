"""Umbrella package contracts: imports, exports, size budget."""

import re
from pathlib import Path

from sequence_extensions import __version__


# ---------------------------------------------------------------- #
# Package smoke test
# ---------------------------------------------------------------- #
def test_imports_and_version():
    # contract: __version__ matches semver-ish \d+.\d+.\d+ (no hardcoded value)
    assert re.match(r"^\d+\.\d+\.\d+$", __version__) is not None


def test_package_exports():
    # contract: __init__ exports the graph_future module and KeyValueTuple
    import sequence_extensions

    assert hasattr(sequence_extensions, "graph_future")
    assert hasattr(sequence_extensions, "KeyValueTuple")
    assert hasattr(sequence_extensions, "ProcessFuture")


# ---------------------------------------------------------------- #
# engine core size budget
# ---------------------------------------------------------------- #
def test_engine_core_size_budget():
    # contract (DR-021, re-based by IMP-042): the engine core is `flow`
    # alone; `futures` is a library in its own right.  Growth must be
    # justified, not silent; crossing the budget triggers a deliberate
    # review, not an automatic refactor.
    import sequence_extensions.flow as flow_pkg

    root = Path(flow_pkg.__file__).parent
    total = 0
    for path in root.rglob("*.py"):
        total += len(path.read_text(encoding="utf-8").splitlines())
    assert total > 0, "size budget counted no source; the guardrail is blind"
    assert total < 5000, f"engine core is {total} lines; budget is 5000 (DR-021)"
