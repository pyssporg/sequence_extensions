import itertools

import pytest

from sequence_extensions import list_ext
from sequence_extensions.ext.gen_ext import gen_ext


@pytest.fixture
def nodes():
    node_top = Node(text="node_top")
    node_1 = Node(text="node_1")
    node_2 = Node(text="node_2")
    node_1_1 = Node(text="node_1_1")
    node_1_2 = Node(text="node_1_2")
    node_2_1 = Node(text="node_2_1")
    node_top.add_child(node_1)
    node_top.add_child(node_2)
    node_1.add_child(node_1_1)
    node_1.add_child(node_1_2)
    node_2.add_child(node_2_1)
    nodes = [node_top, node_1, node_2, node_1_1, node_1_2, node_2_1]
    return nodes


class Node:
    def __init__(self, text="") -> None:
        self.parent = None
        self.children: list = []

        self.text = text

    def add_child(self, node):
        self.children.append(node)
        node.parent = self


def test_iterate(nodes):
    leaf = nodes[-1]
    g1 = gen_ext.iterate(leaf, lambda x: x.parent, continue_when=lambda x: x is not None)
    l1 = list_ext(g1)

    texts = l1.map(lambda x: x.text)

    assert texts == ["node_2", "node_top"]


def test_iterate_continue_when_stops_immediately():
    # continue_when returns False for the very first next item -> nothing is yielded
    assert list(gen_ext.iterate(5, lambda x: x - 1, continue_when=lambda x: False)) == []


def test_iterate_empty_chain():
    # next_func immediately raises StopIteration -> clean empty result
    def empty_iter(x):
        raise StopIteration

    assert list(gen_ext.iterate(5, empty_iter, continue_when=lambda x: True)) == []


def test_iterate_continue_when_none_infinite_bounded():
    # continue_when=None walks forever; bound the consumption with islice
    g = gen_ext.iterate(0, lambda x: x + 1, continue_when=None)
    assert list(itertools.islice(g, 5)) == [1, 2, 3, 4, 5]


def test_iterate_stop_iteration_terminated_next_func():
    # contract: iterate catches StopIteration from next_func and stops
    # cleanly (no RuntimeError)
    def bounded_iter(x):
        if x <= 0:
            raise StopIteration
        return x - 1

    assert list(gen_ext.iterate(3, bounded_iter, continue_when=None)) == [2, 1, 0]


def test_gen_to_list():
    r = gen_ext.to_list(iter([1, 2, 3]))
    assert r == [1, 2, 3]
    assert type(r) is list


def test_iterate_new_semantics():
    # continue_when is called on the *next* item: True keeps yielding, False stops
    # before yielding that item. 5 -> 4 -> 3 -> 2 -> 1 -> (0 stops).
    assert list(gen_ext.iterate(5, lambda x: x - 1, continue_when=lambda x: x > 0)) == [4, 3, 2, 1]
