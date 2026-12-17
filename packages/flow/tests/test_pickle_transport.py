"""Pickle transport for NodeFunction across process boundaries."""

from __future__ import annotations

import pickle

import pytest

from sequence_extensions.flow import node
from sequence_extensions.flow._internal.execution import pickle as transport


def test_register_alias_returns_none_when_function_module_is_absent():
    def orphan():
        return 1

    orphan.__module__ = "no_such_module_for_alias_xyz"
    assert transport.register_alias(orphan, "orphan") is None


def test_pickling_node_function_without_alias_is_refused():
    def orphan():
        return 1

    orphan.__module__ = "no_such_module_for_alias_xyz"
    wrapped = node(orphan)
    with pytest.raises(pickle.PicklingError, match="not picklable"):
        pickle.dumps(wrapped)


def test_rebuild_reports_unimportable_module_and_missing_function():
    with pytest.raises(pickle.UnpicklingError, match="is not importable"):
        transport.rebuild_node_function(
            ("no_such_node_module_xyz", "alias"), 0, 0.0, None, False, "name"
        )

    with pytest.raises(pickle.UnpicklingError, match="is not importable"):
        transport.rebuild_node_function(
            (__name__, "no_such_node_alias"), 0, 0.0, None, False, "name"
        )
