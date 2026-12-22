"""Parameter and attempt-policy public-state contracts."""

from __future__ import annotations

from types import SimpleNamespace

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, node
from sequence_extensions.flow._internal.config import options
from sequence_extensions.flow._internal.config.options import OptionChecks
from sequence_extensions.flow._internal.execution.attempt import AttemptRecords
from sequence_extensions.flow._internal.execution.pass_engine import Pass
from sequence_extensions.flow._internal.params import Params
from sequence_extensions.flow._internal.planning.binding import PlanBinding
from sequence_extensions.futures import AttemptPolicy, RecursiveFuture


class _NodeState(SimpleNamespace):
    __hash__ = object.__hash__


def test_plan_binding_uses_public_parameter_descriptors():
    @node
    def leaf(x: int, scale=2, *args, flag=False, **extra):
        return x, scale, args, flag, extra

    expected = [
        item
        for item in RecursiveFuture.describe_parameters(leaf.fn)
        if item["kind"] not in {"var_positional", "var_keyword"}
    ]
    assert PlanBinding.signature_param_specs(leaf) == expected
    assert PlanBinding.has_var_keyword(leaf.fn) is True
    assert not hasattr(OptionChecks, "signature_parameters")


def test_parameter_spec_builder_returns_only_specs():
    @node
    def leaf(value: int = 3):
        return value

    specs = Params.build_root_specs(leaf, (2,), {})
    assert isinstance(specs, list)
    assert [(spec.name, spec.value) for spec in specs] == [("value", 2)]


def test_flow_nodes_do_not_store_layout():
    @node
    def root(value=1):
        return value

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
    assert all(not hasattr(item, "_layout") for item in graph.nodes)


def test_pass_does_not_cache_node_call_args():
    pass_ = Pass(SimpleNamespace(), None, mode="run")
    assert not hasattr(pass_, "futures")
    assert not hasattr(pass_, "node_call_args")


def test_pass_fallback_projects_raw_future_arguments(monkeypatch):
    future = RecursiveFuture(lambda x, y, *, scale=1: (x, y, scale), 2, 3, scale=4)
    node_state = _NodeState(_future=future, _future_process=False)
    pass_ = Pass(SimpleNamespace(), None, mode="run")
    assert pass_.future_for(node_state) is future
    captured = {}

    def capture(_ctx, _node, **kwargs):
        captured.update(kwargs)
        return {}

    monkeypatch.setattr(AttemptRecords, "node_attempt_record", staticmethod(capture))
    pass_.record_attempt(node_state, 1, "cancelled", None, 0.0)
    assert captured["fallback_args"] == (2, 3)
    assert captured["fallback_kwargs"] == {"scale": 4}


def test_runtime_attempt_validation_delegates_to_attempt_policy(monkeypatch):
    calls = []

    def spy(**kwargs):
        calls.append(kwargs)
        return AttemptPolicy(**kwargs)

    monkeypatch.setattr(options, "AttemptPolicy", spy, raising=False)
    OptionChecks.validate_node_policy(retries=2, retry_delay_seconds=0.25, timeout=3)
    assert calls == [{"retries": 2, "retry_delay": 0.25, "timeout": 3}]
