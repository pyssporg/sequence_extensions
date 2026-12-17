"""Node discovery: duplicate names and the documented node list."""

from __future__ import annotations

import types

import pytest

from sequence_extensions.flow import node
from sequence_extensions.flow_runner import find_nodes
from sequence_extensions.flow_runner._internal.discovery import Discovery


def test_duplicate_node_name_for_different_objects_is_rejected():
    module = types.ModuleType("dupmod")
    module.first = node(lambda: 1, name="same")
    module.second = node(lambda: 2, name="same")
    with pytest.raises(ValueError, match="node name 'same' is defined twice"):
        find_nodes(module)


def test_describe_nodes_reports_first_docstring_line_and_empty_docstring():
    def documented(x):
        """First line.

        More detail.
        """
        return x

    def undocumented(x):
        return x

    module = types.ModuleType("docmod")
    module.documented = node(documented)
    module.undocumented = node(undocumented)
    assert Discovery.describe_nodes(module) == [
        ("documented", "First line."),
        ("undocumented", ""),
    ]
