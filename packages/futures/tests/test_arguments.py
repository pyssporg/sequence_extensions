"""Internal argument layout rules: merge_named / reset_named edge cases."""

import pytest

from sequence_extensions.futures._internal.arguments import Arguments


def _posonly(a, /, b):
    return a, b


def _kwonly(a, *, b=2):
    return a, b


def _var_kw(a, **extra):
    return a, extra


def _varargs(*args):
    return args


def _varargs_kw(*args, **extra):
    return args, extra


def test_merge_named_positional_only_slot_rules():
    arguments = {0: 1, 1: 2}
    merged = Arguments.merge_named(_posonly, arguments, {"a": 10})
    assert merged == {0: 10, 1: 2}
    assert arguments == {0: 1, 1: 2}
    assert Arguments.merge_named(_posonly, arguments, {}) is not arguments
    assert Arguments.merge_named(_posonly, {0: 1}, {"a": 10}) == {0: 10}
    assert Arguments.merge_named(_posonly, {}, {"a": 5}) == {0: 5}
    assert Arguments.merge_named(_posonly, {0: 1, "a": 99}, {"a": 3}) == {0: 3}
    with pytest.raises(TypeError, match="positional-only parameter 'a'"):
        Arguments.merge_named(_posonly, {1: 2}, {"a": 1})


def test_merge_named_positional_or_keyword_keyword_only_and_var_kwargs():
    assert Arguments.merge_named(_posonly, {0: 1, 1: 2}, {"b": 20}) == {0: 1, 1: 20}
    assert Arguments.merge_named(_posonly, {0: 1, 1: 2, "b": 9}, {"b": 20}) == {
        0: 1,
        1: 20,
    }
    assert Arguments.merge_named(_posonly, {0: 1}, {"b": 20}) == {0: 1, "b": 20}
    assert Arguments.merge_named(_kwonly, {0: 1}, {"b": 5}) == {0: 1, "b": 5}
    assert Arguments.merge_named(_var_kw, {0: 1}, {"a": 5}) == {0: 5}
    assert Arguments.merge_named(_var_kw, {}, {"a": 5}) == {"a": 5}
    assert Arguments.merge_named(_var_kw, {0: 1}, {"extra": 2}) == {0: 1, "extra": 2}


def test_merge_named_var_positional_unknown_and_inspectable_fallback():
    with pytest.raises(TypeError, match="does not accept parameter 'args' as keyword"):
        Arguments.merge_named(_varargs, {}, {"args": 1})
    assert Arguments.merge_named(_varargs_kw, {}, {"args": 1}) == {"args": 1}
    assert Arguments.merge_named(_varargs_kw, {}, {"extra": 2}) == {"extra": 2}
    assert Arguments.merge_named(_var_kw, {0: 1}, {"missing": 3}) == {
        0: 1,
        "missing": 3,
    }
    with pytest.raises(
        TypeError, match="function '_posonly' does not accept parameter 'missing'"
    ):
        Arguments.merge_named(_posonly, {0: 1}, {"missing": 3})

    # ``type`` has no inspectable signature; overrides fall back to plain keywords.
    assert Arguments.merge_named(type, {0: 1}, {"meta": 2}) == {0: 1, "meta": 2}


def test_reset_named_positional_only_and_positional_or_keyword():
    assert Arguments.reset_named(
        _posonly, {0: 10, 1: 20}, {0: 1, 1: 2}, "a"
    ) == {0: 1, 1: 20}
    assert Arguments.reset_named(_posonly, {0: 10, 1: 20}, {"a": 7}, "a") == {
        1: 20,
        "a": 7,
    }
    assert Arguments.reset_named(_posonly, {0: 10, 1: 20}, {1: 2}, "a") == {1: 20}
    assert Arguments.reset_named(
        _posonly, {0: 10, 1: 20, "b": 99}, {0: 1, 1: 2}, "b"
    ) == {0: 10, 1: 2}
    assert Arguments.reset_named(_posonly, {0: 10, 1: 20}, {"b": 2}, "b") == {
        0: 10,
        "b": 2,
    }
    assert Arguments.reset_named(_posonly, {0: 10, 1: 20}, {0: 1}, "b") == {0: 10}


def test_reset_named_keyword_varargs_unknown_and_inspectable_fallback():
    assert Arguments.reset_named(_kwonly, {0: 1, "b": 5}, {0: 1}, "b") == {0: 1}
    assert Arguments.reset_named(_kwonly, {0: 1, "b": 5}, {0: 1, "b": 2}, "b") == {
        0: 1,
        "b": 2,
    }
    assert Arguments.reset_named(_var_kw, {0: 1, "extra": 5}, {0: 1}, "extra") == {0: 1}
    assert Arguments.reset_named(
        _var_kw, {0: 1, "extra": 5}, {0: 1, "extra": 0}, "extra"
    ) == {0: 1, "extra": 0}
    assert Arguments.reset_named(_var_kw, {0: 1, "other": 3}, {0: 1}, "other") == {
        0: 1
    }
    assert Arguments.reset_named(
        _var_kw, {0: 1, "other": 3}, {0: 1, "other": 0}, "other"
    ) == {0: 1, "other": 0}
    with pytest.raises(TypeError, match="does not accept parameter 'args' as keyword"):
        Arguments.reset_named(_varargs, {}, {}, "args")
    assert Arguments.reset_named(
        _varargs_kw, {"args": 5, "extra": 6}, {"args": 1}, "args"
    ) == {"args": 1, "extra": 6}
    assert Arguments.reset_named(_varargs_kw, {"args": 5}, {}, "args") == {}
    with pytest.raises(
        TypeError, match="function '_posonly' does not accept parameter 'missing'"
    ):
        Arguments.reset_named(_posonly, {0: 1}, {0: 1}, "missing")

    assert Arguments.reset_named(type, {0: 1, "meta": 2}, {0: 1}, "meta") == {0: 1}
    assert Arguments.reset_named(
        type, {0: 1, "meta": 2}, {0: 1, "meta": 0}, "meta"
    ) == {0: 1, "meta": 0}


def test_describe_parameters_and_bound_parameters():
    def example(a: int, /, b: str, c=3, *args, d, e=None, **extra):
        return a, b, c, args, d, e, extra

    descriptors = Arguments.describe_parameters(example)
    assert [item["name"] for item in descriptors] == ["a", "b", "c", "args", "d", "e", "extra"]
    assert {item["name"]: item["kind"] for item in descriptors} == {
        "a": "positional_only",
        "b": "positional_or_keyword",
        "c": "positional_or_keyword",
        "args": "var_positional",
        "d": "keyword_only",
        "e": "keyword_only",
        "extra": "var_keyword",
    }
    by_name = {item["name"]: item for item in descriptors}
    assert by_name["a"]["type"] == "int" and by_name["b"]["type"] == "str"
    assert by_name["a"]["required"] is True and by_name["c"]["has_default"] is True
    assert by_name["c"]["default"] == 3 and by_name["e"]["default"] is None
    assert by_name["a"]["positional_index"] == 0 and by_name["c"]["positional_index"] == 2
    assert by_name["d"]["positional_index"] is None

    assert Arguments.bound_parameters(example, {0: 1, 1: "x", "c": 4, "d": 5}) == {
        "a": 1,
        "b": "x",
        "c": 4,
        "d": 5,
    }
    assert Arguments.bound_parameters(_var_kw, {0: 1, "extra": 2}) == {"a": 1, "extra": 2}
    assert Arguments.bound_parameters(type, {0: 1, "meta": 2}) == {"meta": 2}
    assert Arguments.describe_parameters(type) == ()
