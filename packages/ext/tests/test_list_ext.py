from statistics import StatisticsError

import pytest

from sequence_extensions import list_ext


def test_init_empty_then_append():
    l1 = list_ext([1, 2, 3, 4])
    assert l1[0] == 1

    l2 = list_ext()
    l2.append(1)
    assert l2[0] == 1


def test_map(simple_int_list):
    b = simple_int_list.map(lambda x: x * 2)

    assert b == [2, 4, 6, 8]


def test_filter(simple_int_list):
    b = simple_int_list.filter(lambda x: x % 2 == 0)

    assert b == [2, 4]


def test_reduce(simple_int_list):
    def _max(a, b):
        return a if a > b else b

    b = simple_int_list.reduce(_max)

    assert b == 4


def test_zip():
    a = list_ext([1, 2])

    b = [1, 2]

    c = a.zip(b)

    assert c == [(1, 1), (2, 2)]


def test_zip_multi_iterable():
    a = list_ext([1, 2])

    c = a.zip([3, 4], [5, 6])

    assert c == [(1, 3, 5), (2, 4, 6)]


def test_zip_unequal_lengths_truncates():
    a = list_ext([1, 2, 3])

    c = a.zip([10, 20])

    assert c == [(1, 10), (2, 20)]


def test_zip_no_iterables_returns_empty():
    # contract: zip() with no extra iterables returns [] (like builtin zip())
    assert list_ext([1, 2, 3]).zip() == []


def test_for_each(simple_int_list):
    b = []

    def _append(x):
        b.append(x)

    result = simple_int_list.for_each(_append)

    assert result is None
    assert b == [1, 2, 3, 4]
    assert simple_int_list == [1, 2, 3, 4]


def test_get_first(simple_int_list):
    assert simple_int_list.first() == 1


def test_get_first_error(empty_list):
    with pytest.raises(IndexError):
        empty_list.first()


def test_first_or_default_returns_none(empty_list):
    assert empty_list.first_or_default() is None


def test_get_first_default_no_error(empty_list):
    assert empty_list.first_or_default(default=1) == 1


def test_first(simple_int_list):
    f = simple_int_list.first(lambda x: x % 2 == 0)

    assert f == 2


def test_last(simple_int_list):
    f = simple_int_list.last(lambda x: x % 2 == 0)

    assert f == 4


def test_last_or_default(simple_int_list):
    f = simple_int_list.last_or_default(lambda x: x == 10, default=None)

    assert f is None


def test_get_last(simple_int_list):
    assert simple_int_list.last() == 4


def test_to_type(simple_int_list):
    fl = simple_int_list.to_type(float)
    assert fl == [1.0, 2.0, 3.0, 4.0]
    assert all([isinstance(f, float) for f in fl])


def test_to_string(simple_int_list):
    s = simple_int_list.to_string()
    assert s == "1, 2, 3, 4"


def test_to_string_pre(simple_int_list):

    s = simple_int_list.to_string(pre=True)
    assert s == ", 1, 2, 3, 4"


def test_to_string_post(simple_int_list):
    s = simple_int_list.to_string(post=True)
    assert s == "1, 2, 3, 4, "


def test_to_string_custom_separator(simple_int_list):
    s = simple_int_list.to_string(separator="|")
    assert s == "1|2|3|4"


def test_to_string_prefix_suffix(simple_int_list):
    # contract: to_string has new prefix="" / suffix="" params (pre/post unchanged)
    s = simple_int_list.to_string(prefix="[", suffix="]")
    assert s == "[1, 2, 3, 4]"


def test_of_type():
    lst = list_ext([1, "2"])
    assert lst.of_type(str) == ["2"]


def test_of_type_bool_vs_int_isinstance_semantics():
    # contract: of_type uses isinstance — bool is a subclass of int
    lst = list_ext([True, 1, 1.0])
    assert lst.of_type(int) == [True, 1]
    assert lst.of_type(bool) == [True]


def test_to_set(simple_int_list):
    assert {1, 2, 3, 4} == simple_int_list.to_set()


def test_to_tuple(simple_int_list):
    assert (1, 2, 3, 4) == simple_int_list.to_tuple()


def test_to_dict_with_keys(simple_int_list):
    d = simple_int_list.to_dict_with_keys(["a", "b", "c", "d"])

    assert d == {"a": 1, "b": 2, "c": 3, "d": 4}


def test_to_dict_with_values(simple_int_list):
    v = simple_int_list.to_dict_with_values(["a", "b", "c", "d"])

    assert v == {1: "a", 2: "b", 3: "c", 4: "d"}


def test_to_dict_with_keys_mismatch_raises():
    # contract: to_dict_with_keys raises ValueError when len(keys) != len(self)
    with pytest.raises(ValueError):
        list_ext([1, 2, 3, 4]).to_dict_with_keys(["a", "b"])


def test_to_dict_with_values_mismatch_raises():
    # contract: to_dict_with_values raises ValueError when len(values) != len(self)
    with pytest.raises(ValueError):
        list_ext([1, 2, 3, 4]).to_dict_with_values(["a", "b"])


def test_to_dict_with_functions(simple_int_list):
    d = simple_int_list.to_dict_with_functions(value_func=lambda x: x * 2)

    assert d == {1: 2, 2: 4, 3: 6, 4: 8}


def test_to_dict_with_functions_key_func_only(simple_int_list):
    d = simple_int_list.to_dict_with_functions(key_func=lambda x: x * 10)

    assert d == {10: 1, 20: 2, 30: 3, 40: 4}


def test_to_dict_with_functions_no_funcs(simple_int_list):
    d = simple_int_list.to_dict_with_functions()

    assert d == {1: 1, 2: 2, 3: 3, 4: 4}


def test_all(simple_int_list):
    results = simple_int_list.all(lambda x: isinstance(x, int))
    assert results is True

    results = simple_int_list.all(lambda x: x == 1)
    assert results is False

    l1 = list_ext([True, True])
    assert l1.all() is True
    l2 = list_ext([True, False])
    assert l2.all() is False


def test_any(simple_int_list):
    results = simple_int_list.any(lambda x: x == 1)
    assert results is True

    results = simple_int_list.any(lambda x: x == 6)
    assert results is False

    l1 = list_ext([True, True])
    assert l1.any() is True
    l2 = list_ext([True, False])
    assert l2.any() is True


def test_contains(simple_int_list):
    assert simple_int_list.contains(4)
    assert not simple_int_list.contains(5)


def test_is_empty(simple_int_list, empty_list):
    assert not simple_int_list.is_empty()
    assert empty_list.is_empty()


def test_single(simple_int_list):
    assert not simple_int_list.is_single()

    result = simple_int_list.single(lambda x: x == 2)
    assert result == 2

    assert list_ext([2]).single() == 2

    # more than one match -> ValueError with a clear message
    with pytest.raises(ValueError, match="Expected exactly one item"):
        simple_int_list.single(lambda x: x % 2 == 0)

    # zero-match case: no item fulfills the condition
    with pytest.raises(ValueError, match="Expected exactly one item"):
        simple_int_list.single(lambda x: x > 100)


def test_call_or_default_default_exception_tuple():
    # contract: default exception is (IndexError, KeyError) — IndexError caught
    assert list_ext.call_or_default(lambda: [][0]) is None
    assert list_ext.call_or_default(lambda: {}["missing"]) is None


def test_call_or_default_typeerror_propagates():
    # contract: a TypeError from a buggy fn PROPAGATES with the default
    def buggy():
        return 1 + "a"

    with pytest.raises(TypeError):
        list_ext.call_or_default(buggy)


def test_get_item_or_default_direct():
    lst = list_ext([1, 2])
    assert lst.get_item_or_default(5, default="x") == "x"
    assert lst.get_item_or_default(-1) == 2
    assert lst.get_item_or_default(0) == 1


def test_get_item_or_default_typeerror_caught():
    # contract: get_item_or_default("a", default="D") returns "D" (TypeError caught)
    lst = list_ext([1, 2])
    assert lst.get_item_or_default("a", default="D") == "D"


def test_chainmap():

    lst = list_ext([{"a": 1}, {"b": 2}, {"c": 3}])

    d = lst.chainmap()

    assert d == {"a": 1, "b": 2, "c": 3}


def test_chainmap_duplicate_key_first_wins():

    lst = list_ext([{"a": 1}, {"a": 2, "b": 3}])

    d = lst.chainmap()

    assert d == {"a": 1, "b": 3}


def test_chainmap_empty():
    assert list_ext([]).chainmap() == {}


def test_chainmap_non_dict_items_raise():
    # ChainMap over non-dict items raises (IndexError/TypeError from ChainMap)
    with pytest.raises((IndexError, TypeError)):
        list_ext([{"a": 1}, [1, 2]]).chainmap()


def test_window_map(simple_int_list):
    def f(a, b):
        return a + b

    assert simple_int_list.window_map(f) == [3, 5, 7]

    def f(a, b, c):
        return a + b + c

    assert simple_int_list.window_map(f, n=3) == [6, 9]


def test_window_map_n_greater_than_len(simple_int_list):
    assert simple_int_list.window_map(lambda a, b: a + b, n=5) == []


def test_window(simple_int_list):

    assert simple_int_list.window() == [[1, 2], [2, 3], [3, 4]]

    assert simple_int_list.window(n=3) == [[1, 2, 3], [2, 3, 4]]

    assert simple_int_list.window(n=1) == [[1], [2], [3], [4]]

    assert simple_int_list.window(n=5) == []


def test_window_inner_windows_are_list_ext():
    # contract: window inner windows are list_ext
    windows = list_ext([1, 2, 3]).window()
    assert isinstance(windows[0], list_ext)
    assert isinstance(windows[1], list_ext)


def test_call_or_default_default_on_exception():
    assert list_ext.call_or_default(lambda: 1 / 0, default=5, exception=ZeroDivisionError) == 5


def test_call_or_default_custom_exception_class():
    class MyError(Exception):
        pass

    def _raise(e):
        raise e

    assert (
        list_ext.call_or_default(
            lambda: _raise(MyError("x")),
            default="d",
            exception=MyError,
        )
        == "d"
    )

    # a different exception type is NOT caught
    with pytest.raises(MyError):
        list_ext.call_or_default(
            lambda: _raise(MyError("x")),
            default="d",
            exception=KeyError,
        )


def test_call_or_default_no_exception_passthrough():
    assert list_ext.call_or_default(lambda: 42) == 42


def test_intersect_basic():
    r = list_ext([1, 2, 3]).intersect([2, 3, 4])
    assert set(r) == {2, 3}
    assert isinstance(r, list_ext)


def test_intersect_empty():
    assert list_ext([1, 2, 3]).intersect([4, 5]) == []


def test_intersect_with_tuple():
    assert list_ext([1, 2]).intersect((2, 3)) == [2]


def test_union_basic():
    r = list_ext([1, 2, 3]).union([3, 4, 5])
    assert set(r) == {1, 2, 3, 4, 5}
    assert isinstance(r, list_ext)


def test_union_dedup():
    r = list_ext([1, 1, 2]).union([2, 2, 3])
    assert set(r) == {1, 2, 3}
    assert len(r) == 3


def test_union_with_set():
    r = list_ext([1, 2]).union({3, 4})
    assert set(r) == {1, 2, 3, 4}


def test_average():
    assert list_ext([1, 2, 3, 4]).average() == 2.5


def test_average_empty_raises():
    with pytest.raises(StatisticsError):
        list_ext().average()


def test_average_non_numeric_raises():
    with pytest.raises(TypeError):
        list_ext(["a", "b"]).average()


def test_max_min():
    assert list_ext([1, 5, 3]).max() == 5
    assert list_ext([1, 5, 3]).min() == 1
    with pytest.raises(ValueError):
        list_ext().max()
    with pytest.raises(ValueError):
        list_ext().min()


def test_window_zero_raises():
    with pytest.raises(ValueError):
        list_ext([1, 2, 3]).window(n=0)


def test_window_map_requires_func():
    with pytest.raises(TypeError):
        list_ext([1, 2, 3]).window_map()


def test_single_empty_and_zero_match():
    with pytest.raises(ValueError, match="Expected exactly one item"):
        list_ext().single()
    with pytest.raises(ValueError, match="Expected exactly one item"):
        list_ext([1, 2]).single(lambda x: x > 5)
