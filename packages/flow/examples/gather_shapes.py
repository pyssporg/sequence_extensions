"""gather shape variants: list, tuple, namedtuple, dict, set, bare, iterable."""

from __future__ import annotations

from collections import namedtuple

from sequence_extensions.flow import FlowExecutor, gather, node

Pair = namedtuple("Pair", "left right")


@node
def shape_leaf(value: int) -> int:
    return value


@node
def shapes_root():
    first = shape_leaf(1)
    second = shape_leaf(2)
    third = shape_leaf(3)
    return gather(
        {
            "bare": gather(first),
            "dict": gather({"left": first, "right": second}),
            "frozenset": gather(frozenset({second, third})),
            "iterable": gather(iter([first, second])),
            "list": gather([first, second]),
            "pair": gather(Pair(first, second)),
            "set": gather({first, third}),
            "tuple": gather((first, second)),
        }
    )


def gather_shapes(*, workers: int = 1) -> dict:
    """Run one graph that gathers every supported container shape."""
    with FlowExecutor(max_workers=workers, log=None) as flow:
        run = flow.run(flow.construct(flow.lazy_root(shapes_root), expand=True))
    result = run.result
    return {
        "bare": result["bare"],
        "dict": result["dict"],
        "frozenset": sorted(result["frozenset"]),
        "frozenset_type": type(result["frozenset"]).__name__,
        "iterable": result["iterable"],
        "list": result["list"],
        "pair": list(result["pair"]),
        "pair_type": type(result["pair"]).__name__,
        "set": sorted(result["set"]),
        "set_type": type(result["set"]).__name__,
        "status": run.status,
        "tuple": list(result["tuple"]),
        "tuple_type": type(result["tuple"]).__name__,
    }
