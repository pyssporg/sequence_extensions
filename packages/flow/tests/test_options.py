"""FlowExecutor settings validation and defaults."""

from __future__ import annotations

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, node


def test_executor_defaults():
    flow = FlowExecutor()
    assert flow.max_workers == 16
    assert flow.process_workers is None
    assert flow.log == "runs"
    assert flow.summary is False
    assert flow.fixed_clock is False
    assert flow.name is None


def test_executor_validation():
    with pytest.raises(ValueError, match="max_workers"):
        FlowExecutor(max_workers=0)
    with pytest.raises(ValueError, match="process_workers"):
        FlowExecutor(process_workers=0)
    with pytest.raises(ValueError, match="log"):
        FlowExecutor(log=123)
    with pytest.raises(ValueError, match="summary"):
        FlowExecutor(summary="yes")
    with pytest.raises(ValueError, match="fixed_clock"):
        FlowExecutor(fixed_clock=1)
    with pytest.raises(ValueError, match="name"):
        FlowExecutor(name="")
    with pytest.raises(ValueError, match="pool"):
        FlowExecutor(pool=object())
    with pytest.raises(ValueError, match="either pool= or process_workers"):
        from sequence_extensions.futures import RecursivePool

        FlowExecutor(pool=RecursivePool(max_workers=1), process_workers=1)


def test_empty_log_string_disables_log():
    @node
    def campaign():
        return 1

    with FlowExecutor(log="") as flow:
        run = flow.run(construct_node(flow, campaign))
    assert run.log is None


def test_context_manager_returns_executor():
    with FlowExecutor(log=None) as flow:
        assert isinstance(flow, FlowExecutor)
