# futures examples — the futures library

Runnable tours for `sequence-extensions-futures`.
`packages/futures/tests/test_examples.py` executes them as part of `pytest`, so
the examples cannot drift from the library.

Run from the repository root:

```bash
python packages/futures/examples/graph_futures.py
```

## `graph_futures.py` — the dependency-graph facet

Build a diamond (`base` → `left` / `right` → `total`), chain a node that
returns another future, and handle the two failure modes of a future pool.

```bash
python packages/futures/examples/graph_futures.py
```

```text
diamond:  50
chained:  20
plain:    20
node error: ZeroDivisionError
timeout:    TimeoutError
```

Worth noticing:

- `GraphFuture(fn, dependency, ...)` replaces dependency arguments with their
  results before `fn` runs. `base` runs once, `left` and `right` in parallel.
- A node function may return another `GraphFuture`; its result is forwarded
  without holding a worker.
- Any `concurrent.futures.Future` is a dependency too, so a graph can join a
  future produced outside the graph layer.
- A node's exception propagates from `pool.result()`; `wait_timeout=` bounds the
  wait, not the node body.
- `with GraphPool(...)` is the cleanup form: pending nodes are cancelled on
  exit and the executor is shut down.

## Contract and examples

The [futures reference](../docs/reference.md) owns the API contract: signatures,
parameters, return values, and raised errors. This folder owns the runnable
tour; `packages/futures/tests/` owns verification. There is no inline example
catalogue, so the documentation cannot drift from a copy that no test runs.
