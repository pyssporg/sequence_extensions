# graph — reference

This file owns per-method signatures, parameters, return values, and raised
errors only. The public surface and import paths are owned by
[Graph public interface](/packages/graph/docs/breakdown/02-architecture/public-interface.md);
scheduling, lifetime, chaining, and cancellation semantics are owned by
[Graph substrate](/packages/graph/docs/breakdown/02-architecture/graph-substrate.md).
Runnable usage lives in
[`packages/graph/examples/`](/packages/graph/examples/README.md), and
verification lives in `packages/graph/tests/`.

## API reference

## `GraphFuture`

`class GraphFuture` — one node in the dependency graph.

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
def result(self, wait_timeout=None)
```

- **Parameters:** `wait_timeout` (optional) — seconds to wait before giving up.
- **Returns:** the node's result (or the forwarded result of a chained inner graph).
- **Raises:** `RuntimeError` when the node is not bound to a pool and is not done; `TimeoutError` on `wait_timeout` expiry; `concurrent.futures.CancelledError` when the node was cancelled (directly or because a dependency failed); the node function's exception propagates (`SystemExit`/`KeyboardInterrupt` arrive wrapped in `RuntimeError`).
- **Description:** Block until the node's result is available and return it.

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
def exception(self, wait_timeout=None)
```

- **Parameters:** `wait_timeout` (optional) — seconds to wait.
- **Returns:** the exception raised by the node's function, or `None` if it completed successfully.
- **Raises:** `TimeoutError` on wait expiry; `concurrent.futures.CancelledError` when the node was cancelled.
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

### `resolve_arguments`

```python
def resolve_arguments(self)
```

- **Parameters:** none.
- **Returns:** `(args, kwargs)` — this node's arguments with every dependency future replaced by its result.
- **Raises:** the dependency's own exception if it failed; `concurrent.futures.CancelledError` if it was cancelled.
- **Description:** Materialise this node's arguments for execution; public so a dispatching pool subclass can resolve them in the parent.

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

---

## `GraphPool`

`class GraphPool` — bind and evaluate a `GraphFuture` graph.

### `__init__`

```python
def __init__(self, max_workers: int | None = 16)
```

- **Parameters:** `max_workers` (`int | None`, default `16`) — maximum worker threads; `None` leaves the executor choice to the standard library.
- **Returns:** nothing (constructor).
- **Raises:** `ValueError` when `max_workers` is not a positive integer and is not `None`.
- **Description:** Create a pool.

### `result`

```python
def result(self, gf: GraphFuture, wait_timeout=None)
```

- **Parameters:** `gf` (`GraphFuture`) — the graph node to evaluate; `wait_timeout` (optional) — seconds to wait.
- **Returns:** the result of `gf` (the whole reachable graph is evaluated).
- **Raises:** `ValueError("dependency cycle detected")` on cyclic graphs; `ValueError` if a reachable node is already bound to another pool; `TimeoutError` on wait expiry; `concurrent.futures.CancelledError` when `gf` or a dependency was cancelled; exceptions raised by node functions propagate.
- **Description:** Evaluate the graph reachable from `gf` and return its result.

### `bind`

```python
def bind(self, gf: GraphFuture) -> None
```

- **Parameters:** `gf` (`GraphFuture`) — the graph node to bind.
- **Returns:** nothing.
- **Raises:** `ValueError("dependency cycle detected")` on cyclic graphs; `ValueError` if a reachable node is already bound to another pool.
- **Description:** Bind the graph reachable from `gf` without reading any result.

### `__enter__`

```python
def __enter__(self) -> "GraphPool"
```

- **Parameters:** none.
- **Returns:** `GraphPool` — the pool itself.
- **Raises:** `RuntimeError` on re-entry (`"GraphPool.__enter__ called more than once"`).
- **Description:** Enter the pool context and return the pool.

### `__exit__`

```python
def __exit__(self, exc_type, exc_val, exc_tb) -> None
```

- **Parameters:** the standard context-manager exception triple.
- **Returns:** `None` (any exception from the `with` body propagates).
- **Raises:** nothing directly.
- **Description:** Exit the pool context.

### Subclass dispatch hooks

Not public API; the supported extension seam. `_submit_node` is the base method that locks, handles shutdown, ensures the executor, and calls `_dispatch`; a dispatch failure is settled on the node.

```python
def _ensure_executor(self) -> None
def _dispatch(self, node, executor) -> None
```

- **`_ensure_executor`:** create the executor and store it in `self._executor`. The default creates a bounded `ThreadPoolExecutor`.
- **`_dispatch`:** hand a ready `node` to `executor`; default `executor.submit(node._run)`. It must settle `node.future` exactly once and must not raise.

---

## Module functions

### `is_dependency`

```python
def is_dependency(value) -> bool
```

- **Parameters:** `value` — any object.
- **Returns:** `bool` — `True` when `value` is a `GraphFuture` or a plain `concurrent.futures.Future`; otherwise `False`.
- **Raises:** nothing.
- **Description:** Report whether a value is a graph dependency.

### `iter_postorder`

```python
def iter_postorder(nodes, deps_of, *, visiting=None)
```

- **Parameters:** `nodes` — an iterable of root nodes, walked in order; `deps_of` — a callable returning the iterable of a node's dependencies; `visiting` (keyword-only, optional) — a set of node ids (`id(node)`) that count as already in progress across calls.
- **Returns:** a generator yielding each reachable node exactly once, after all of its dependencies; the order of a node's dependencies is preserved, so the yield order is deterministic and a diamond join is emitted once.
- **Raises:** `ValueError("dependency cycle detected")` when a node is reached again while still being visited.
- **Description:** Yield the dependency-graph nodes reachable from `nodes`, leaves first.

### `normalise_exception`

```python
def normalise_exception(exc) -> Exception
```

- **Parameters:** `exc` — any raised value.
- **Returns:** `exc` itself when it is an `Exception`; otherwise `RuntimeError(f"{type(exc).__qualname__}: {exc}")`.
- **Raises:** nothing.
- **Description:** Give every settlement an ordinary exception; a worker cannot propagate `SystemExit`/`KeyboardInterrupt` to the caller.

### `settle_exception`

```python
def settle_exception(future, exc) -> None
```

- **Parameters:** `future` — a `concurrent.futures.Future`; `exc` — the exception to settle it with.
- **Returns:** nothing.
- **Raises:** nothing. A done future is left untouched, and `concurrent.futures.InvalidStateError` from a cancellation race is swallowed.
- **Description:** Settle `future` with `normalise_exception(exc)` unless it is already done.
