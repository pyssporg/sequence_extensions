"""Current root-input binding: signatures, reserved names, and defaults."""

from __future__ import annotations

import pytest

from sequence_extensions.flow import node
from sequence_extensions.flow._internal.planning import binding
from sequence_extensions.flow._internal.planning.binding import RootBinding


def test_root_binding_covers_positional_keyword_only_and_defaults():
    def fn(a, /, b, c=3, *, d=4, **extra):
        return a, b, c, d, extra

    args, kwargs = RootBinding.bind_inputs(fn, {"a": 1, "b": 2, "d": 9}, reserved="plan")
    assert args == (1, 2, 3)
    assert kwargs == {"d": 9}

    args, kwargs = RootBinding.bind_inputs(lambda **kw: kw, {"plan": 5}, reserved="plan")
    assert (args, kwargs) == ((), {"plan": 5})

    args, kwargs = RootBinding.bind_inputs(lambda **kw: kw, {"x": 1}, reserved="plan")
    assert (args, kwargs) == ((), {"x": 1})

    args, kwargs = RootBinding.bind_inputs(lambda plan=11: plan, {}, reserved="plan")
    assert (args, kwargs) == ((11,), {})


def test_root_binding_rejects_reserved_and_unknown_inputs():
    with pytest.raises(ValueError, match="must be positional"):
        RootBinding.bind_inputs(lambda *, plan: plan, {"plan": 1}, reserved="plan")
    with pytest.raises(ValueError, match="must be positional"):
        RootBinding.bind_inputs(lambda *plan: plan, {"plan": (1,)}, reserved="plan")
    with pytest.raises(ValueError, match="must be positional"):
        RootBinding.bind_inputs(lambda **plan: plan, {"plan": 1}, reserved="plan")
    with pytest.raises(ValueError, match="unknown root input"):
        RootBinding.bind_inputs(lambda x: x, {"x": 1, "nope": 2}, reserved="plan")
    with pytest.raises(ValueError, match="invalid root inputs"):
        RootBinding.bind_inputs(lambda a, b: (a, b), {"a": 1}, reserved="plan")


def test_signature_failures_fall_back_to_plain_mapping(monkeypatch):
    def boom(_fn):
        raise TypeError("no signature")

    monkeypatch.setattr(binding.inspect, "signature", boom)
    assert RootBinding.bind_inputs(lambda x: x, {"x": 1}, reserved="plan") == ((), {"x": 1})


def test_root_inputs_from_plan_uses_defaults_and_rejects_missing_required():
    decoded = {"parameters": [{"name": "x", "required": False, "default": 7}]}
    assert RootBinding.root_inputs_from_plan(node(lambda x=7: x), decoded) == ((), {"x": 7})

    decoded = {"parameters": [{"name": "x", "required": True, "default": None}]}
    with pytest.raises(ValueError, match="missing required root parameter"):
        RootBinding.root_inputs_from_plan(node(lambda x: x), decoded)
