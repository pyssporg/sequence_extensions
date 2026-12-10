# graph — package breakdown

## Purpose and scope

This folder is the authoritative current-state record for the `graph`
distribution: a reader uses it to decide what the dependency-graph substrate
guarantees and where its interface ends, and without it those package facts
drift back into the umbrella product breakdown.

`GraphFuture` nodes form a DAG and `GraphPool` executes them on a bounded thread
pool. This is the execution substrate, not the flow product. The distribution
has zero runtime dependencies, and the dependency direction is one way: the flow
layer imports and subclasses this substrate, while `graph` never imports
`sequence_extensions.flow`
([graph `__init__.py:1`](/packages/graph/src/sequence_extensions/graph/__init__.py),
[`process_pool.py:36`](/packages/flow/src/sequence_extensions/flow/_execution/process_pool.py)).

## Public interface

The package is imported as `sequence_extensions.graph`. The umbrella facade
re-exports `GraphFuture`, `GraphPool`, and the `graph_future` module from
`sequence_extensions`; `is_dependency` and `iter_postorder` stay on the package
path (`sequence_extensions.graph`).

- `GraphFuture` is one DAG node whose function runs after its dependency
  arguments resolve
  ([`graph_future.py:91`](/packages/graph/src/sequence_extensions/graph/graph_future.py)).
- `GraphPool` drives binding and evaluation on a bounded thread pool
  ([`graph_future.py:352`](/packages/graph/src/sequence_extensions/graph/graph_future.py)).
- `graph_future` is the module that carries all four public names
  ([`graph_future.py:1`](/packages/graph/src/sequence_extensions/graph/graph_future.py)).
- `is_dependency` reports whether a value is a `GraphFuture` or a plain
  `concurrent.futures.Future`
  ([`graph_future.py:33`](/packages/graph/src/sequence_extensions/graph/graph_future.py)).
- `iter_postorder` is the deterministic leaves-first dependency walk with cycle
  detection
  ([`graph_future.py:49`](/packages/graph/src/sequence_extensions/graph/graph_future.py)).

Signatures, callable contracts, and the DAG, chaining, and timeout examples live
in [`reference.md`](/packages/graph/docs/reference.md).

## Architecture and boundaries

- `graph_future.py` is the whole implementation: one module, no internal
  package.
- Scheduling is event-driven over a bounded `ThreadPoolExecutor`; `max_workers`
  defaults to 16 and the executor is created lazily
  ([`graph_future.py:377`](/packages/graph/src/sequence_extensions/graph/graph_future.py)).
- `GraphPool.bind` and `GraphPool.result` walk the DAG post-order, reject cycles
  with `ValueError`, and raise `TimeoutError` when a result wait expires
  ([`graph_future.py:447`](/packages/graph/src/sequence_extensions/graph/graph_future.py),
  [`graph_future.py:496`](/packages/graph/src/sequence_extensions/graph/graph_future.py)).
- `__exit__` cancels only the nodes bound to that pool, so concurrent flows in
  one process do not cancel each other
  ([`graph_future.py:420`](/packages/graph/src/sequence_extensions/graph/graph_future.py)).
- `_submit_node` is the dispatch seam a subclass overrides to change how a bound
  node is executed; the flow package uses it for a recording no-op pool and a
  process pool
  ([`graph_future.py:471`](/packages/graph/src/sequence_extensions/graph/graph_future.py),
  [`dag.py:46`](/packages/flow/src/sequence_extensions/flow/_planning/dag.py),
  [`process_pool.py:130`](/packages/flow/src/sequence_extensions/flow/_execution/process_pool.py)).
- Dependency direction is `graph <- flow`: flow imports graph, and graph has no
  reverse import
  ([`dag.py:12`](/packages/flow/src/sequence_extensions/flow/_planning/dag.py)).

## Implementation

The source is `/packages/graph/src/sequence_extensions/graph/`. The
distribution is `sequence-extensions-graph`, version 3.2.0, with
`dependencies = []` and Python `>=3.11`
([`pyproject.toml:6`](/packages/graph/pyproject.toml)).

## Verification

The suite is `/packages/graph/tests/`: `test_graph_future.py` covers the
substrate and `test_examples.py` runs the tour. Run it from the repository root
with `pytest packages/graph/tests`. The section policy assigns these tests the
`level_component` marker
([`markers.py:33`](/markers.py)), and `test_graph_future.py` imports the names
from the umbrella root, so a passing run also proves the `sequence_extensions`
re-export ([`test_graph_future.py:10`](/packages/graph/tests/test_graph_future.py)).

## Operation

Install the distribution directly, or install the umbrella that carries it:

```bash
pip install sequence-extensions-graph
pip install sequence-extensions-flow
```

```python
from sequence_extensions import GraphFuture, GraphPool


def double(x):
    return x * 2


with GraphPool(max_workers=2) as pool:
    base = GraphFuture(double, 5)
    total = GraphFuture(lambda x: x + 1, base)
    assert pool.result(total) == 11
```

With only the graph distribution installed, import from
`sequence_extensions.graph` instead of the umbrella root.

## Files in this breakdown

None yet: this README is the only file in the folder.
