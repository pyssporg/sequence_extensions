# graph — reference

`sequence-extensions-graph` is the execution substrate: `GraphFuture` nodes form
a DAG and `GraphPool` evaluates it on a bounded thread pool. The runnable tour is
[`packages/graph/examples/graph_futures.py`](/packages/graph/examples/graph_futures.py);
design is owned by the [graph breakdown](/packages/graph/docs/breakdown/README.md)
and the [components map](/packages/umbrella/docs/breakdown/02-architecture/components.md).

## Usage

## graph_future

Dependency-graph futures evaluated with a bounded thread pool:

```python
from sequence_extensions import GraphFuture, GraphPool


def add(x, y):
    return x + y


with GraphPool(max_workers=4) as pool:
    a = GraphFuture(lambda: 1)
    b = GraphFuture(lambda: 2)
    c = GraphFuture(add, a, b)  # waits for a and b
    result = pool.result(c)  # 3
```

`GraphFuture` nodes may depend on other nodes; results are resolved automatically. `GraphPool` can also be used without the context manager (the executor is created lazily on first use).

### graph_future — advanced usage

```python
from sequence_extensions import GraphFuture, GraphPool


# Chaining: a function returning another GraphFuture forwards its result.
# Plain concurrent.futures.Future values are dependencies too, and are
# forwarded when returned.
def outer():
    return GraphFuture(lambda: 20)


with GraphPool(max_workers=4) as pool:
    chained = GraphFuture(outer)
    pool.result(chained)  # 20

    # Cycle detection: a cyclic dependency graph raises ValueError("dependency cycle detected")

    # Exceptions raised by a node's function propagate from pool.result()
    bad = GraphFuture(lambda: 1 / 0)
    pool.result(bad)  # raises ZeroDivisionError

    # Timeout: GraphPool.result(gf, timeout=...) raises TimeoutError if not ready in time
    fast = GraphFuture(lambda: 42)
    pool.result(fast, timeout=5)  # 42
```

Pool lifecycle, cancellation scope, and re-entry are owned by
[components](/packages/umbrella/docs/breakdown/02-architecture/components.md); the
API reference below lists the errors each method raises.

## API reference

## `GraphFuture`

`class GraphFuture` — a small dependency-graph future. Build a graph by passing other `GraphFuture` objects (or plain `concurrent.futures.Future` values) as arguments; dependency arguments are replaced with their results by the time the function executes. The scheduling model is owned by [components](/packages/umbrella/docs/breakdown/02-architecture/components.md).

### `__init__`

```python
def __init__(self, *args, **kwargs)
```

- **Parameters:** the function is normally the first positional argument. The keyword form `GraphFuture(function=fn, args=(...))` is also accepted. `*args` / `**kwargs` are arguments for `function`; any `GraphFuture` or `concurrent.futures.Future` values among them become **dependencies** (their results are substituted in before execution). When a positional function is present, a keyword named `function` or `args` is an ordinary node argument, not a constructor keyword.
- **Returns:** nothing (constructor).
- **Raises:** `TypeError` when no function is supplied.
- **Description:** Create a node; `GraphFuture` values among the arguments become dependencies.

### `result`

```python
def result(self, timeout=None)
```

- **Parameters:** `timeout` (optional) — seconds to wait before giving up.
- **Returns:** the node's result (or the forwarded result of a chained inner graph).
- **Raises:** `RuntimeError` when the node is not bound to a pool and is not done; `TimeoutError` on `timeout` expiry; the node function's exception propagates (`SystemExit`/`KeyboardInterrupt` arrive wrapped in `RuntimeError`).
- **Description:** Block until the node's result is available and return it. Evaluate an unbound node with `pool.result(gf)` or `pool.bind(gf)` first.

### `has_result`

```python
def has_result(self) -> bool
```

- **Parameters:** none.
- **Returns:** `bool` — `True` only when the node completed successfully (done, not cancelled, no exception).
- **Raises:** nothing.
- **Description:** Check whether the node has a successful result.

### `done`

```python
def done(self) -> bool
```

- **Parameters:** none.
- **Returns:** `bool` — passthrough to `self.future.done()`.
- **Raises:** nothing.
- **Description:** Check whether the node is done.

### `cancelled`

```python
def cancelled(self) -> bool
```

- **Parameters:** none.
- **Returns:** `bool` — passthrough to `self.future.cancelled()`.
- **Raises:** nothing.
- **Description:** Check whether the node was cancelled.

### `exception`

```python
def exception(self, timeout=None)
```

- **Parameters:** `timeout` (optional) — seconds to wait.
- **Returns:** the exception raised by the node's function, or `None` if it completed successfully.
- **Raises:** `TimeoutError` on timeout.
- **Description:** Return the node's exception, if any.

### `add_done_callback`

```python
def add_done_callback(self, fn) -> None
```

- **Parameters:** `fn` (`Callable`) — callback invoked with the future when it completes.
- **Returns:** `None`.
- **Raises:** nothing.
- **Description:** Attach a done callback (passthrough to `self.future.add_done_callback`).

### `set_name`

```python
def set_name(self, name) -> "GraphFuture"
```

- **Parameters:** `name` (`str`) — human-readable name for the node.
- **Returns:** `GraphFuture` — `self`, for chaining.
- **Raises:** nothing.
- **Description:** Set a human-readable name for this node.

### `__str__`

```python
def __str__(self) -> str
```

- **Parameters:** none.
- **Returns:** `str` — human-readable one-liner: `[GraphFuture] <id> <name> done=<bool> queued=<bool>`.
- **Raises:** nothing.
- **Description:** Human-readable one-liner description of the node.

### `__repr__`

```python
def __repr__(self) -> str
```

- **Parameters:** none.
- **Returns:** `str` — detailed one-liner including the node's arguments.
- **Raises:** nothing.
- **Description:** Detailed one-liner description including the node's arguments.

### Chaining

A node's `function` may return another `GraphFuture` or a plain `concurrent.futures.Future`; that inner future is chained onto the node and its result is **forwarded** as the node's result, without holding the worker.

---

## `GraphPool`

`class GraphPool` — evaluate a `GraphFuture` graph with a bounded thread pool; the scheduling model is owned by [components](/packages/umbrella/docs/breakdown/02-architecture/components.md).

### `__init__`

```python
def __init__(self, max_workers: int = 16)
```

- **Parameters:** `max_workers` (`int`, default `16`) — max worker threads; the executor is created lazily on first use.
- **Returns:** nothing (constructor).
- **Raises:** nothing.
- **Description:** Create a pool; the executor is created lazily on first use.

### `result`

```python
def result(self, gf: GraphFuture, timeout=None)
```

- **Parameters:** `gf` (`GraphFuture`) — the graph node to evaluate; `timeout` (optional) — seconds to wait.
- **Returns:** the result of `gf` (the whole reachable graph is evaluated).
- **Raises:** `ValueError("dependency cycle detected")` on cyclic graphs; `TimeoutError` on timeout; exceptions raised by node functions propagate.
- **Description:** Evaluate the graph reachable from `gf` and return its result.

### `bind`

```python
def bind(self, gf: GraphFuture) -> None
```

- **Parameters:** `gf` (`GraphFuture`) — the graph node to bind.
- **Returns:** nothing.
- **Raises:** `ValueError("dependency cycle detected")` on cyclic graphs; `ValueError` if a reachable node is already bound to another pool.
- **Description:** Bind the graph reachable from `gf` without touching any result: submit every ready leaf, wire the rest for event-driven scheduling. A **pure bind** — unlike `result(gf, timeout=0)`, it never raises a settled node's own exception. This is the call `node.submit()` uses.

### `__enter__`

```python
def __enter__(self) -> "GraphPool"
```

- **Parameters:** none.
- **Returns:** `GraphPool` — the pool itself.
- **Raises:** `RuntimeError` on re-entry (`"GraphPool.__enter__ called more than once"`).
- **Description:** Create the executor and return the pool (rejects re-entry).

### `__exit__`

```python
def __exit__(self, exc_type, exc_val, exc_tb) -> None
```

- **Parameters:** the standard context-manager exception triple.
- **Returns:** `None` (any exception from the `with` body propagates).
- **Raises:** nothing directly.
- **Description:** Cancel **this pool's** pending nodes, then shut the executor down. Cancellation is pool-scoped: nodes bound to other pools (e.g. a concurrent flow's pool in the same process) are untouched.

### Lifecycle notes

Pool-scoped cancellation, cycle detection, ownership, and shutdown behaviour are owned by [components](/packages/umbrella/docs/breakdown/02-architecture/components.md); a cancelled node's `result()` raises `CancelledError`, re-entry raises `RuntimeError`, and each method above lists the rest of its errors.
