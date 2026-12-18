"""Umbrella package contracts: imports and exports."""

import re

from sequence_extensions import __version__


# ---------------------------------------------------------------- #
# Package smoke test
# ---------------------------------------------------------------- #
def test_imports_and_version():
    # contract: __version__ matches semver-ish \d+.\d+.\d+ (no hardcoded value)
    assert re.match(r"^\d+\.\d+\.\d+$", __version__) is not None


def test_package_exports():
    # contract: __init__ exports the three futures names and KeyValueTuple
    import sequence_extensions

    assert hasattr(sequence_extensions, "RecursiveFuture")
    assert hasattr(sequence_extensions, "RecursivePool")
    assert hasattr(sequence_extensions, "KeyValueTuple")
    assert hasattr(sequence_extensions, "AttemptPolicy")
    assert not hasattr(sequence_extensions, "GraphFuture")
