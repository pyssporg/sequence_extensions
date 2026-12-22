"""Plan input binding: signature edge cases, reserved names, and reachability."""

from __future__ import annotations

from types import FunctionType, ModuleType

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, node
from sequence_extensions.flow._internal.planning import binding
from sequence_extensions.flow._internal.planning.binding import PlanBinding

helper_module = None
node_registry = None


def _call_referenced():
    return referenced()  # noqa: F821


def _call_nested_referenced():
    if helpers.inner.referenced is None:  # noqa: F821
        return cycle()  # noqa: F821
    return helpers.inner.referenced()  # noqa: F821


def _visit_inner_only():
    return helpers.inner  # noqa: F821


def _visit_inner_referenced():
    return helpers.inner.referenced()  # noqa: F821


def _plan(**parameters):
    return {
        "schema": "flow-plan/3",
        "parameters": [
            {
                "name": name,
                "type": "",
                "required": False,
                "default": None,
                "value": value,
            }
            for name, value in parameters.items()
        ],
        "nodes": [],
        "edges": [],
    }


def test_construct_from_plan_binds_positional_keyword_only_and_defaults():
    @node
    def root(a, /, b=2, *, c=3):
        return [a, b, c]

    doc = _plan(a=1, c=4)
    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root, plan=doc)
        assert flow.run(graph).result == [1, 2, 4]


def test_plan_root_default_value_used_when_entry_has_no_value():
    @node
    def root(x=7):
        return x

    doc = {
        "schema": "flow-plan/3",
        "parameters": [
            {
                "name": "x",
                "type": "int",
                "required": False,
                "default": 7,
            }
        ],
        "nodes": [],
        "edges": [],
    }
    with FlowExecutor(log=None) as flow:
        assert flow.run(construct_node(flow, root, plan=doc)).result == 7


def test_bind_inputs_covers_positional_defaults_and_extra_kwargs():
    def fn(a, /, b, c=3, *, d=4, **extra):
        return a, b, c, d, extra

    args, kwargs = PlanBinding.bind_inputs(fn, {"a": 1, "b": 2, "d": 9}, reserved="plan")
    assert args == (1, 2, 3)
    assert kwargs == {"d": 9}

    args, kwargs = PlanBinding.bind_inputs(lambda **kw: kw, {"plan": 5}, reserved="plan")
    assert args == ()
    assert kwargs == {"plan": 5}

    args, kwargs = PlanBinding.bind_inputs(lambda **kw: kw, {"x": 1}, reserved="plan")
    assert (args, kwargs) == ((), {"x": 1})

    args, kwargs = PlanBinding.bind_inputs(lambda plan=11: plan, {}, reserved="plan")
    assert (args, kwargs) == ((11,), {})


def test_bind_inputs_rejects_reserved_and_unknown_inputs():
    with pytest.raises(ValueError, match="must be positional"):
        PlanBinding.bind_inputs(lambda *, plan: plan, {"plan": 1}, reserved="plan")

    with pytest.raises(ValueError, match="must be positional"):
        PlanBinding.bind_inputs(lambda *plan: plan, {"plan": (1,)}, reserved="plan")

    with pytest.raises(ValueError, match="must be positional"):
        PlanBinding.bind_inputs(lambda **plan: plan, {"plan": 1}, reserved="plan")

    with pytest.raises(ValueError, match="unknown root input"):
        PlanBinding.bind_inputs(lambda x: x, {"x": 1, "nope": 2}, reserved="plan")

    with pytest.raises(ValueError, match="invalid root inputs"):
        PlanBinding.bind_inputs(lambda a, b: (a, b), {"a": 1}, reserved="plan")


def test_signature_failures_fall_back_to_plain_mapping(monkeypatch):
    def boom(_fn):
        raise TypeError("no signature")

    monkeypatch.setattr(binding.inspect, "signature", boom)
    assert PlanBinding.bind_inputs(lambda x: x, {"x": 1}, reserved="plan") == ((), {"x": 1})
    assert PlanBinding.has_var_keyword(lambda x: x) is False
    assert PlanBinding.signature_param_specs(node(lambda: 1)) == []

    called = {"n": 0}

    def once(_fn):
        called["n"] += 1
        if called["n"] == 1:
            raise TypeError("no signature")
        # The second call belongs to bind_inputs; let it fail the same way.
        raise ValueError("no signature")

    monkeypatch.setattr(binding.inspect, "signature", once)
    decoded = {
        "parameters": [{"name": "x", "type": "", "required": False, "default": None, "value": 1}]
    }
    assert PlanBinding.root_inputs_from_plan(node(lambda **kw: kw), decoded) == ((), {"x": 1})


def test_root_inputs_from_plan_rejects_missing_required():
    decoded = {"parameters": [{"name": "x", "type": "", "required": True, "default": None}]}
    with pytest.raises(ValueError, match="missing required root parameter"):
        PlanBinding.root_inputs_from_plan(node(lambda x: x), decoded)


def test_prepare_plan_rejects_unknown_node_parameter_and_accepts_varkw(tmp_path):
    @node
    def leaf(x, y=1):
        return x + y

    @node
    def loose(**kw):
        return kw

    @node
    def root():
        return leaf(1)

    @node
    def loose_root():
        return loose(a=1)

    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root)
        plan = flow.export_plan(graph)
        leaf_entry = next(n for n in plan["nodes"] if n["name"] == "leaf")
        leaf_entry["params"].append(
            {"name": "nope", "type": "", "required": False, "default": None, "value": 1}
        )
        with pytest.raises(ValueError, match="unknown parameter 'nope'"):
            construct_node(flow, root, plan=plan)

        graph2 = construct_node(flow, loose_root)
        plan2 = flow.export_plan(graph2)
        loose_entry = next(n for n in plan2["nodes"] if n["name"] == "loose")
        loose_entry["params"].append(
            {"name": "extra", "type": "", "required": False, "default": None, "value": 2}
        )
        loaded = construct_node(flow, loose_root, plan=plan2)
        assert flow.run(loaded).result == {"a": 1}


def test_construct_plan_accepts_root_var_keyword_inputs():
    @node
    def root(plan, **extra):
        return {"plan": plan, "extra": extra}

    doc = _plan(plan=1, tag="x")
    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root, plan=doc)
        assert flow.run(graph).result == {"plan": 1, "extra": {"tag": "x"}}


def test_reachable_node_functions_scans_containers_defaults_and_closure():
    @node
    def leaf1():
        return 1

    @node
    def leaf2():
        return 2

    @node
    def leaf3():
        return 3

    @node
    def leaf4():
        return 4

    twin_fn = leaf2.fn

    @node
    def twin():
        return twin_fn()

    default_payload = (
        {"a": leaf1},
        [leaf2, twin],
        {leaf3},
        frozenset({leaf4}),
    )

    def helper(payload=default_payload, *, kw=leaf3):
        return payload, kw

    root = node(helper)
    found = PlanBinding.reachable_node_functions(root)
    assert {"leaf1", "leaf2", "leaf3", "leaf4", "twin", "helper"} <= set(found)


def test_reachable_node_functions_handles_builtins_and_empty_closure_cells():
    builtin_node = node(len)
    found = PlanBinding.reachable_node_functions(builtin_node)
    assert "len" in found

    def outer():
        x = 1

        def inner():
            return x  # noqa: F821

        del x
        return inner

    empty_cell_fn = outer()
    found = PlanBinding.reachable_node_functions(node(empty_cell_fn))
    assert any(nf.fn is empty_cell_fn for nf in found.values())


def test_reachable_node_functions_visits_global_names_and_nested_codes():
    @node
    def referenced():
        return 1

    holder = {"node": referenced}

    def root():
        def nested():
            return holder

        return nested

    found = PlanBinding.reachable_node_functions(node(root))
    assert "referenced" in found


def test_reachable_node_functions_scans_module_attribute_helper_calls(monkeypatch):
    @node
    def referenced():
        return 1

    @node
    def unrelated():
        return 2

    helpers = ModuleType("helpers")
    helpers.referenced = referenced
    helpers.unrelated = unrelated
    helpers.submit = FunctionType(_call_referenced.__code__, vars(helpers), "submit")
    monkeypatch.setitem(globals(), "helper_module", helpers)

    def root():
        return helper_module.submit()

    found = PlanBinding.reachable_node_functions(node(root))
    assert {"root", "referenced"} <= set(found)
    assert "unrelated" not in found


def test_reachable_node_functions_handles_nested_module_and_helper_cycles(monkeypatch):
    @node
    def referenced():
        return 1

    helpers = ModuleType("helpers")
    inner = ModuleType("helpers.inner")
    helpers.helpers = helpers
    helpers.inner = inner
    inner.helpers = helpers
    inner.referenced = referenced
    helpers.cycle = FunctionType(_call_nested_referenced.__code__, vars(helpers), "cycle")
    monkeypatch.setitem(globals(), "helper_module", helpers)

    def root():
        return helper_module.cycle()

    found = PlanBinding.reachable_node_functions(node(root))
    assert "referenced" in found


def test_prepare_plan_validates_module_helper_nodes_before_root_composition(monkeypatch):
    calls = {"root": 0}

    @node
    def referenced(expected=1):
        return expected

    helpers = ModuleType("helpers")
    helpers.referenced = referenced
    helpers.submit = FunctionType(_call_referenced.__code__, vars(helpers), "submit")
    monkeypatch.setitem(globals(), "helper_module", helpers)

    @node
    def root():
        calls["root"] += 1
        return helper_module.submit()

    doc = _plan()
    doc["nodes"].append(
        {
            "id": 1,
            "name": "referenced",
            "kind": "node",
            "path": ["root", "referenced"],
            "instance": 1,
            "auto_resolve": False,
            "policy": {"retries": 0, "retry_delay_seconds": 0.0, "timeout": None},
            "params": [
                {
                    "name": "unexpected",
                    "type": "",
                    "required": False,
                    "default": None,
                    "value": 1,
                }
            ],
        }
    )
    with FlowExecutor(log=None) as flow:
        with pytest.raises(ValueError, match="unknown parameter 'unexpected' on node 'referenced'"):
            construct_node(flow, root, plan=doc)
    assert calls["root"] == 0


def test_reachable_node_functions_module_visits_keep_active_name_context(monkeypatch):
    @node
    def referenced():
        return 1

    @node
    def unrelated():
        return 2

    helpers = ModuleType("helpers")
    inner = ModuleType("helpers.inner")
    helpers.helpers = helpers
    helpers.inner = inner
    inner.referenced = referenced
    inner.unrelated = unrelated
    helper_globals = {"helpers": helpers}
    helpers.first = FunctionType(_visit_inner_only.__code__, helper_globals, "first")
    helpers.second = FunctionType(_visit_inner_referenced.__code__, helper_globals, "second")
    monkeypatch.setitem(globals(), "helper_module", helpers)

    def root():
        return helper_module.first, helper_module.second

    found = PlanBinding.reachable_node_functions(node(root))
    assert "referenced" in found
    assert "unrelated" not in found


def test_prepare_plan_binds_node_behind_module_in_container(monkeypatch):
    @node
    def referenced(expected=1):
        return expected

    @node
    def unrelated():
        return 2

    helpers = ModuleType("helpers")
    helpers.referenced = referenced
    helpers.unrelated = unrelated
    helpers.submit = FunctionType(_call_referenced.__code__, vars(helpers), "submit")
    monkeypatch.setitem(globals(), "node_registry", {"helpers": helpers})

    @node
    def root():
        return node_registry["helpers"].submit()

    doc = _plan()
    doc["nodes"].append(
        {
            "id": 1,
            "name": "referenced",
            "kind": "node",
            "path": ["root", "referenced"],
            "instance": 1,
            "auto_resolve": False,
            "policy": {"retries": 0, "retry_delay_seconds": 0.0, "timeout": None},
            "params": [
                {
                    "name": "expected",
                    "type": "",
                    "required": False,
                    "default": 1,
                    "value": 3,
                }
            ],
        }
    )
    with FlowExecutor(log=None) as flow:
        graph = construct_node(flow, root, plan=doc)
        assert flow.run(graph).result == 3
    found = PlanBinding.reachable_node_functions(root)
    assert "referenced" in found
    assert "unrelated" not in found
