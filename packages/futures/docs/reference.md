# futures — reference

This file owns per-method signatures, parameters, return values, and raised
errors only. The public surface and import paths are owned by
[Futures public interface](/packages/futures/docs/breakdown/02-architecture/public-interface.md);
scheduling, lifetime, returned-work resolution, and cancellation semantics are owned by
[Futures library mechanics](/packages/futures/docs/breakdown/02-architecture/graph-substrate.md).
Runnable usage lives in the small example functions under
[`packages/futures/examples/`](/packages/futures/examples/README.md), with
`packages/futures/examples/cli.py` as the command-line runner, and
verification lives in `packages/futures/tests/`.

## API reference

`GraphFuture`, `AttemptPolicy`, and `GraphPool` live on the module paths
`sequence_extensions.futures.node`, `.policy`, and `.pool` respectively, and
are re-exported from the `sequence_extensions.futures` package root. That root
exports seven names: the three objects, `CycleError`, and `Edge`, `GraphShape`,
and `snapshot`. The `mechanics` module path carries the generic helpers; the
`shape` module path carries the shape snapshot names, which are also re-exported
from the package root (not from the umbrella).

## `GraphFuture`

`class GraphFuture` — one node in the dependency graph.

`GraphFuture` is future-like, not a `concurrent.futures.Future`: `isinstance` is false and `concurrent.futures.wait`/`as_completed` reject it. It implements `result`, `exception`, `done`, `cancelled`, `cancel`, and `add_done_callback`; the wait parameter is named `wait_timeout`, and `add_done_callback` passes the node's underlying `concurrent.futures.Future` to the callback, not the node. A node's raw `future` and its `result`/`run` return values carry exactly what its body produced, including a returned `GraphFuture` or plain `Future`; inline execution does not resolve or schedule returned work. A `GraphPool` resolves returned work separately through the outcome future returned by `submit` and awaited by `result`.

`override(**named)`, `reset_override(name)`, `override_arguments`, and `reset_arguments` mutate only stored `arguments`/`dependencies` and bump the node's revision; they are independent of any pool and of execution state, work at any time including during a running evaluation, and reject an invalid or reserved name with `TypeError` before mutation. An active override stays active across evaluations until replaced or reset; a reset restores an explicit input or function default and detaches a future dependency edge. `graph` renders the reachable shape without executing it; `run` executes the node inline without a pool, starting a fresh evaluation state and calling `execute` on every call with `guard` before blocking; reading a prior outcome is `result`. `execute` is the public inline execution seam, `settle_exception` and `settle_result` settle the node once, and `cancellation_cause` reports the failed dependency behind a cancellation. `name` is settable through `set_name`; `future` is the underlying settlement handle used by a dispatch hook.

### Static methods

`GraphFuture.is_dependency`, `GraphFuture.iter_postorder`, `GraphFuture.dependency_graph`, and `GraphFuture.validate` are the graph helpers. They are the only spelling — there is no module-level twin — so a caller who imports only `GraphFuture` and `GraphPool` reaches the common call surface. The settlement helpers live on the [`mechanics` module path](#module-mechanics).

### `__init__`

```python
def __init__(
    self,
    *args,
    process=False,
    policy=None,
    timeout=None,
    retries=0,
    retry_delay=0.0,
    on_attempt=None,
    on_start=None,
    on_end=None,
    on_error=None,
    guard=None,
    **kwargs,
)
```

- **Parameters:** the function is normally the first positional argument. The keyword form `GraphFuture(function=fn, args=(...))` is also accepted. `*args` / `**kwargs` are arguments for `function`; any `GraphFuture` or `concurrent.futures.Future` values among them become **dependencies** (their results are substituted in before execution). When a positional function is present, a keyword named `function` or `args` is an ordinary node argument, not a constructor keyword. The attempt options are reserved keyword-only names, so a function argument with one of those names is not supported:
  - `policy` (`AttemptPolicy | None`, default `None`) — bundled attempt options; the flat `timeout`/`retries`/`retry_delay`/`on_attempt` keywords are sugar for it. Pass one or the other, not both (`TypeError` otherwise).
  - `process` (`bool`, default `False`) — run the body in the pool thread, or with `True` in a child process through the private child-process attempt engine after dependencies resolve. A returned future is not supported in process mode and settles a `TypeError`.
  - `timeout` (`float | None`, default `None`) — seconds one attempt may run; in thread mode the attempt runs through `run_with_timeout` and a timed-out attempt cannot be stopped; in process mode the child is killed.
  - `retries` (`int`, default `0`) — extra attempts after the first; `0` means one attempt.
  - `retry_delay` (`float`, default `0.0`) — seconds to wait between attempts; the wait wakes on `cancel()`.
  - `on_attempt` (`Callable | None`, default `None`) — called once per attempt in both modes as `on_attempt(attempt, status, error, duration)`; `attempt` is 1-based, `status` is `"ok"`, `"error"`, `"timeout"`, or `"cancelled"`, `error` is the failure or `None`, and `duration` is monotonic seconds. An exception raised by the callback is swallowed.
  - `on_start` (`Callable | None`, default `None`) — fired once per node execution when the node begins (its first attempt), before the body is called; not called when the node never starts. Called as `on_start(node)`; an exception raised by the callback is swallowed.
  - `on_end` (`Callable | None`, default `None`) — fired once per node execution when the node settles (success, failure, or cancellation), called as `on_end(node)`; an exception raised by the callback is swallowed.
  - `on_error` (`Callable | None`, default `None`) — fired once when the node settles with an exception, called as `on_error(node, error)` immediately before `on_end`; not called for cancellation; an exception raised by the callback is swallowed.
  - `guard` (`Callable | None`, default `None`) — invoked as `guard(future)` before `result()` blocks on a not-yet-done node and before every fresh `run()` execution; it may raise to reject the wait (the flow layer uses this for its in-body deadlock guard).
- **Returns:** nothing (constructor).
- **Raises:** `TypeError` when no function is supplied or `on_attempt`/`on_start`/`on_end`/`on_error`/`guard` is not callable; `ValueError` for a non-positive or non-finite `timeout`, a negative `retries`, or a negative or non-finite `retry_delay`.
- **Description:** Create a node; `GraphFuture` values among the arguments become dependencies. With all attempt options at their defaults the node runs the direct single-attempt path as before. Lifecycle hooks fire per node execution: a node cancelled after it starts reports `on_start` then `on_end` with no `on_error`; pending or pre-start cancellation and cancellation from a failed dependency report nothing; every execution, including repeated `run()` calls and re-execution after an override or reset, fires the lifecycle hooks again per execution; hook exceptions are swallowed.

### `result`

```python
def result(self, wait_timeout=None)
```

- **Parameters:** `wait_timeout` (optional) — seconds to wait before giving up.
- **Returns:** the node's own result exactly as its body produced it, including a returned `GraphFuture` or plain `Future` object; returned work is not resolved or scheduled.
- **Raises:** plain `RuntimeError` when the node has not been evaluated yet and is not done (use `pool.result`, `pool.submit`, or `run()`); `TimeoutError` on `wait_timeout` expiry; `concurrent.futures.CancelledError` when the node was cancelled (directly or because a dependency failed); the node function's exception propagates (`SystemExit`/`KeyboardInterrupt` arrive wrapped in `RuntimeError`).
- **Description:** Block until the node's own result is available and return it unchanged. A returned future is stored and returned as an object, not flattened; `GraphPool.result` resolves returned work to its final value. Calling `result()` before any evaluation raises plain `RuntimeError`; evaluate through a pool or `run()` first. Reading a settled result reuses the stored outcome without executing the body again; call `run()` to execute the body afresh.

### `run`

```python
def run(self)
```

- **Parameters:** none.
- **Returns:** the node's own result exactly as its body produced it, including a returned `GraphFuture` or plain `Future` object; returned work is not resolved or scheduled.
- **Raises:** the node function's exception propagates (`SystemExit`/`KeyboardInterrupt` arrive wrapped in `RuntimeError`); process mode settles a `TypeError` when the body returns a future.
- **Description:** Execute the node inline and return its exact body result. No pool is involved: the body runs on the calling thread (`process=True` still spawns a child), and no pool ownership or freeze applies. A returned `GraphFuture` or plain `Future` is returned unchanged and neither scheduled nor awaited, so it stays pending until the caller or a graph evaluation resolves it. Every call executes the body fresh: any previous result, error, cancellation, or cleared state is discarded, stale completions from an older evaluation cannot settle the new run, lifecycle and attempt hooks fire for the new execution, and the body runs again. `run()` never returns a cached outcome; the caller reuses a prior result by reading it with `result()` instead of calling `run()` again. `guard` fires before blocking on the fresh not-yet-done execution, matching `result()`. `run()` resets evaluation state, applies guard, and calls `execute()`.

### `execute`

```python
def execute(self, epoch=None) -> None
```

- **Parameters:** `epoch` (optional) — the evaluation epoch to execute; omitted uses the node's current epoch.
- **Returns:** `None`.
- **Raises:** nothing directly; a node body's exception settles on the node's future (`SystemExit`/`KeyboardInterrupt` arrive wrapped in `RuntimeError`), a process-mode future return settles a `TypeError`, and a dispatch failure settles through `settle_exception`.
- **Description:** Public inline execution seam for workers and pool subclasses. It runs the current evaluation on the calling thread (spawning a child in process mode), fires `on_start`/`on_end`/`on_error` lifecycle hooks, and settles `future` at most once with exactly the body result, including a returned future not resolved or scheduled here. A supplied `epoch` that is not the node's current epoch, or a node already started or settled, is left alone. `run()` starts a fresh evaluation state, fires guard, and calls `execute()`; `execute()` itself does not reset stale state; the default `GraphPool.submit_to_executor` dispatches `node.execute(node._epoch)`.

### `settle_exception`

```python
def settle_exception(self, exc, *, epoch=None) -> None
```

- **Parameters:** `exc` — the exception to settle the node with; `epoch` (keyword-only, optional) — the evaluation epoch that produced it.
- **Returns:** `None`.
- **Raises:** nothing; a done or cancelled future is left untouched, and the `concurrent.futures.InvalidStateError` from the cancellation race is swallowed.
- **Description:** Settle this node's future with `normalise_exception(exc)` at most once. A supplied `epoch` that is not the node's current epoch is ignored instead of settling the current future. Flow calls it as `node.settle_exception(exc)` for cancellation and dispatch races. Use it when you hold a `GraphFuture`; when you hold any `concurrent.futures.Future`, call the module-level `settle_exception(future, exc)` instead.

### `settle_result`

```python
def settle_result(self, value, *, epoch=None) -> bool
```

- **Parameters:** `value` — the result value to settle the node with; `epoch` (keyword-only, optional) — the evaluation epoch that produced it.
- **Returns:** `bool` — `True` when this call set the result, `False` when the future was already done or cancelled or the supplied `epoch` was stale.
- **Raises:** nothing; a done or cancelled future is left untouched, and the `concurrent.futures.InvalidStateError` from the cancellation race is swallowed.
- **Description:** Settle this node's future with `value` at most once, the public value-side twin of `settle_exception`. With `epoch` supplied, a stale completion from a previous evaluation is ignored. The value is stored as given and is not normalised.

### `graph`

```python
def graph(self) -> str
```

- **Parameters:** none.
- **Returns:** `str` — deterministic ASCII rendering of the shape reachable from this node, equal to `GraphShape.snapshot(self).render()`.
- **Raises:** `CycleError("dependency cycle detected")` for a cyclic graph.
- **Description:** Render the node's reachable graph without executing or starting an evaluation. The text lists nodes in post-order with index, name, function name, and a `[root]` marker, then edges in dataflow direction (dependency `->` dependent) with their `declared`/`returned` kinds; duplicate names get a `#index` suffix, unsafe names are quoted and escaped, and no memory addresses appear.

### `succeeded`

```python
def succeeded(self) -> bool
```

- **Parameters:** none.
- **Returns:** `bool` — `True` only when the node completed successfully (done, not cancelled, no exception).
- **Raises:** nothing.
- **Description:** Check whether the node succeeded.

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

### `cancel`

```python
def cancel(self) -> bool
```

- **Parameters:** none.
- **Returns:** `bool` — `True` when the node was cancelled by this call, `False` when it was already done (including already cancelled).
- **Raises:** nothing.
- **Description:** Cancel this node; idempotent. A pending node is cancelled before dispatch and never runs; its pending pool-resolved outcome is cancelled too. A running node ends cancelled immediately: in process mode the node's process attempt is cancelled and its child killed; in thread mode a per-node cancel flag is set, no further retries run, a `retry_delay` wait wakes, and a late attempt result is discarded while the worker stays occupied until the body returns. Dependents cancel through the dependency cascade; upstream nodes are untouched. After the node is done it has no effect.

### `cancellation_cause`

```python
def cancellation_cause(self)
```

- **Parameters:** none.
- **Returns:** the nearest failed dependency's exception object behind this node, including a failure reached through returned work or the pool-resolved outcome, or `None` when no dependency failed.
- **Raises:** nothing.
- **Description:** Walk declared dependencies breadth-first from this node without mutating anything. For a `GraphFuture` dependency it also follows its last returned `GraphFuture` edge, the plain future returned by its body when raw, and its pool-resolved outcome when settled. A dependency that settled with an exception — through its pool-resolved outcome when one exists, otherwise its raw future — is returned as the cause; a cancelled dependency is descended through because it was itself blocked; pending, successful, and non-future values are skipped. Plain `concurrent.futures.Future` dependencies are leaves with no declared nested dependencies, and each future is visited once, so a shared chain or diamond is traversed linearly. `None` means no dependency failed, so any cancellation came from the caller or the pool instead.

### `override`

```python
def override(self, **named) -> "GraphFuture"
```

- **Parameters:** `named` — keyword values merged into the node's arguments by callable parameter name. The target may be an explicit input (an argument supplied at construction) or a default variable (a parameter with a default not supplied at construction), so a default applies unless overridden. Each named value may be a plain value, an object held by reference (mutations later remain visible; the library does not copy it), or a future (`GraphFuture` or `concurrent.futures.Future`) treated as a dependency and resolved before the call. A positional parameter replaces its existing positional slot; a positional-or-keyword slot is replaced in place or added as a keyword; keyword-only and `**kwargs` names are accepted; a positional-only name uses an existing slot or the next free positional slot; an uninspectable callable receives names as keywords.
- **Returns:** `GraphFuture` — `self`, for chaining.
- **Raises:** `TypeError` for a reserved option name (`process`, `policy`, `timeout`, `retries`, `retry_delay`, `on_attempt`, `on_start`, `on_end`, `on_error`, `guard`), an unknown parameter when the callable has no `**kwargs`, or a positional-only parameter with no matching slot, before any mutation.
- **Description:** `override` is independent of pools and execution state; no bind step is required, and it may be called before, during, or after a run. It merges `named` values into stored `arguments` for explicit inputs and default variables alike, recomputes `dependencies`, and bumps the node's revision. A running attempt finishes with the snapshot it started with and its result is not retroactively changed; the next evaluation detects the revision change and re-runs the changed target plus its downstream dependents selectively, following declared and returned edges, while settled upstream nodes are reused. The override stays active: the overridden argument uses it on every execution and evaluation until replaced by another override or removed with `reset_override(name)`, including repeated standalone `run()` calls and re-executions after upstream or other changes. Legacy `override_arguments` (wholesale replace) and `reset_arguments` (wholesale restore construction arguments) work at any time and follow the same revision and lazy re-evaluation path.

### `reset_override`

```python
def reset_override(self, name) -> "GraphFuture"
```

- **Parameters:** `name` (`str`) — the parameter name whose override is removed.
- **Returns:** `GraphFuture` — `self`, for chaining.
- **Raises:** `TypeError` for a reserved option name (`process`, `policy`, `timeout`, `retries`, `retry_delay`, `on_attempt`, `on_start`, `on_end`, `on_error`, `guard`) or an unknown name the callable does not accept (when it has no `**kwargs`), before mutation.
- **Description:** `reset_override` is independent of pools and execution state; no bind is required, and it may be called before, during, or after a run. It removes the named override and restores that argument's baseline. An explicit input returns to its construction-time value; a default variable goes back to its function default; a future override is detached from the dependency edge and the baseline restored. The positional slot, keyword, or function-default placement follows the callable signature; a positional-only default with no existing positional slot cannot be addressed by name and resetting it is a no-op. Dependencies are recomputed from the restored arguments and the node's revision is bumped. A running attempt finishes with its start-time snapshot and result; the next evaluation detects the revision change and selectively re-runs the changed target and its downstream dependents, with settled upstream nodes reused. Removing an active override counts as a change like an override. Legacy `reset_arguments` remains wholesale and works at any time.

### `override_arguments`

```python
def override_arguments(self, *args, **kwargs) -> "GraphFuture"
```

- **Parameters:** `*args` / `**kwargs` — the replacement arguments, with the same rules as the constructor.
- **Returns:** `GraphFuture` — `self`, for chaining.
- **Raises:** `TypeError` for a reserved argument name (`process`, `policy`, `timeout`, `retries`, `retry_delay`, `on_attempt`, `on_start`, `on_end`, `on_error`, `guard`), before any mutation.
- **Description:** Legacy wholesale replacement: replace `arguments` wholesale and recompute `dependencies`, so dependency substitution uses the new values. Wholesale replacement, not a merge: pass the complete argument set. Works at any time, including during a running evaluation; it bumps the revision so the next evaluation re-runs the changed target and its downstream dependents selectively, while settled upstream stays reused. Use `override` for named merge and `reset_override` for per-name reset.

### `reset_arguments`

```python
def reset_arguments(self) -> "GraphFuture"
```

- **Parameters:** none.
- **Returns:** `GraphFuture` — `self`, for chaining.
- **Raises:** nothing.
- **Description:** Legacy wholesale restore: restore the construction-time arguments, recomputing `dependencies`. Undoes `override_arguments` wholesale — including dependencies re-derived from the default values. Works at any time, including during a running evaluation; it bumps the revision so the next evaluation re-runs the affected path lazily. Use `override` for named changes and `reset_override` for one named reset.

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
- **Returns:** `(args, kwargs)` — this node's arguments with each dependency replaced by its value: inside a pool evaluation, the pool-resolved outcome (returned `GraphFuture`/plain `Future` chains recursively resolved); in a standalone run, the dependency's raw result unchanged.
- **Raises:** the dependency's own exception or resolution failure if it failed; `concurrent.futures.CancelledError` if it was cancelled.
- **Description:** Materialise this node's arguments for execution; part of the supported subclass contract for a dispatching pool (see [Subclass dispatch hooks](#subclass-dispatch-hooks)). Under a pool, dependency substitution uses the resolved outcome rather than a returned future object; standalone `run` does not resolve returned work.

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

`class GraphPool` — evaluate a `GraphFuture` graph on a bounded thread pool.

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
def result(self, graph_future: GraphFuture, wait_timeout=None)
```

- **Parameters:** `graph_future` (`GraphFuture`) — the graph node to evaluate; `wait_timeout` (optional) — seconds to wait.
- **Returns:** the pool-resolved result of `graph_future` — returned `GraphFuture` and plain `Future` chains resolved recursively to the actual final value (the whole reachable graph is evaluated).
- **Raises:** `CycleError("dependency cycle detected")` on cyclic declared graphs or returned-work cycles; `TimeoutError` on wait expiry; `concurrent.futures.CancelledError` when `graph_future`, a dependency, or returned work was cancelled; exceptions raised by node functions and failures inside returned work propagate.
- **Description:** Start or join evaluation of the graph reachable from `graph_future` from its current state, using this pool, and return the final resolved value; equivalent to `submit(graph_future).result(timeout=wait_timeout)`. The graph node's own `future`/`result` remains exactly what its body returned (including a returned future); resolution belongs to the pool outcome. Repeat `result` or `submit` on an unchanged graph returns the cached result; two pools may submit the same graph without ownership errors, with single-flight joining the current evaluation. Nodes are not claimed or owned; same-graph returned `GraphFuture` work is scheduled into the same evaluation without binding, and returned plain futures are joined value-only.

### `submit`

```python
def submit(self, graph_future: GraphFuture) -> concurrent.futures.Future
```

- **Parameters:** `graph_future` (`GraphFuture`) — the root graph node to evaluate.
- **Returns:** `concurrent.futures.Future` — the pool-resolved outcome future, distinct from `graph_future.future`; returned `GraphFuture`/plain `Future` chains are resolved recursively to the final value or failure.
- **Raises:** `CycleError("dependency cycle detected")` on cyclic declared graphs; returned-work cycles surface on the returned future rather than raising from `submit`; node exceptions are not raised by `submit` itself.
- **Description:** Non-blocking evaluation entry. Starts or ensures evaluation from the graph's current state and returns the pool-resolved outcome future without raising a settled node's own exception. Repeat `submit` or `result` on an unchanged graph returns the cached result; two pools may submit the same graph without ownership errors, and a second submission joins the current evaluation through single-flight. No node is claimed or owned; a closed pool returns a cancelled outcome future. Read the outcome through the returned future or `result`; same-graph returned `GraphFuture` work is scheduled into the same evaluation without binding, returned plain futures are joined value-only, and a failure or cancellation inside returned work surfaces on the outcome.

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
- **Description:** Exit the pool context: cancel work scheduled on this pool that is still pending, cancel their pool-resolved outcomes, and shut down the executor.

### `close`

```python
def close(self) -> None
```

- **Parameters:** none.
- **Returns:** nothing.
- **Raises:** nothing directly.
- **Description:** Shut down the pool: cancel pending scheduled work and their pool-resolved outcomes and stop the executor. Idempotent and terminal; a closed pool leaves work cancelled. Equivalent to the context-manager exit, for callers that do not use `with`.

### Subclass dispatch hooks

Supported subclass contract; the hook names are not package-root exports. The hooks are stable across minor releases; a subclass may override them. Everything under `_internal` is internal.

`schedule_node` is the base method that handles shutdown, ensures the executor, and calls `submit_to_executor`; a dispatch failure is settled on the node. It takes no bind lock and claims no ownership. `resolve_arguments`, `execute`, `settle_exception`, and `settle_result` (above) are part of the same contract; the default `submit_to_executor` submits `node.execute(node._epoch)` to the executor.

```python
def ensure_executor(self) -> None
def submit_to_executor(self, node, executor) -> None
def settle_exception(self, exc, *, epoch=None) -> None
def settle_result(self, value, *, epoch=None) -> bool
```

- **`ensure_executor`:** create the executor and store it in `self._executor`. The default creates a bounded `ThreadPoolExecutor`.
- **`submit_to_executor`:** hand a ready `node` to `executor`; it remains the supported dispatch seam. The default submits `node.execute(node._epoch)` to the executor. It must settle `node.future` exactly once and must not raise; a subclass that dispatches elsewhere calls `node.execute` or settles through `node.settle_exception`/`node.settle_result`.
- **`settle_exception`:** takes `exc`, the exception that failed the node, and settles this node's future with it exactly once; a done or cancelled future is left untouched, a stale `epoch` is ignored, and the `concurrent.futures.InvalidStateError` from the cancellation race is swallowed. A `BaseException` (`SystemExit`, `KeyboardInterrupt`) is wrapped as `RuntimeError`. Flow calls it as `node.settle_exception(exc)` for cancellation and dispatch races. Use it when you hold a `GraphFuture`; when you hold a `concurrent.futures.Future`, call the module-level `settle_exception(future, exc)` instead.
- **`settle_result`:** takes `value` and settles this node's future with it at most once, returning `True` when it set the result and `False` when the future was already done or cancelled or the supplied `epoch` was stale. The value is not normalised, and the cancellation race is swallowed.

---

## Named error types

`CycleError` is a public subclass of the builtin it replaced, so a handler written against `ValueError` keeps working while a precise handler can name the cause.

| Type | Builtin base | Raised when |
| --- | --- | --- |
| `CycleError` | `ValueError` | The declared graph is cyclic (`iter_postorder`, `dependency_graph`, `GraphFuture.validate`, `GraphPool.submit`/`.result`), or returned work forms a cycle during pool resolution (`GraphPool.submit`'s outcome / `.result`). |

`TypeError` (no function supplied, invalid override/reset name, process-mode future return), `RuntimeError` (node result read before any evaluation, pool re-entry), `TimeoutError` (wait expiry), `concurrent.futures.CancelledError` (cancelled node or returned work), and a plain `ValueError` (invalid `max_workers`) remain builtins.

---

## GraphFuture static methods

### `GraphFuture.is_dependency`

```python
def is_dependency(value) -> bool
```

- **Parameters:** `value` — any object.
- **Returns:** `bool` — `True` when `value` is a `GraphFuture` or a plain `concurrent.futures.Future`; otherwise `False`.
- **Raises:** nothing.
- **Description:** Report whether a value is a graph dependency.

### `GraphFuture.iter_postorder`

```python
def iter_postorder(nodes, deps_of, *, visiting=None)
```

- **Parameters:** `nodes` — an iterable of root nodes, walked in order; `deps_of` — a callable returning the iterable of a node's dependencies; `visiting` (keyword-only, optional) — a set of node ids (`id(node)`) that count as already in progress across calls.
- **Returns:** a generator yielding each reachable node exactly once, after all of its dependencies; the order of a node's dependencies is preserved, so the yield order is deterministic and a diamond join is emitted once.
- **Raises:** `CycleError("dependency cycle detected")` when a node is reached again while still being visited.
- **Description:** Yield the dependency-graph nodes reachable from `nodes`, leaves first.

### `GraphFuture.dependency_graph`

```python
def dependency_graph(futures)
```

- **Parameters:** `futures` — one root `GraphFuture`, or an iterable of root nodes.
- **Returns:** `dict[GraphFuture, tuple[GraphFuture, ...]]` — each reachable node exactly once, in `iter_postorder` order (leaves first, declared argument order preserved, deterministic), mapped to its direct dependencies that are themselves `GraphFuture`s.
- **Raises:** `CycleError("dependency cycle detected")` for a cyclic declared graph.
- **Description:** Map each reachable node to its direct graph dependencies; plain `concurrent.futures.Future` dependencies are omitted, and a future returned from a node body is recorded at run time for pool resolution and returned-edge snapshots, not as a declared dependency.

### `GraphFuture.validate`

```python
def validate(roots, dependencies=None) -> None
```

- **Parameters:** `roots` — a single `GraphFuture` or an iterable of roots, walked in order (with a caller `dependencies` callable, pass an iterable or a single non-iterable node); `dependencies` (optional) — a caller callable returning a node's dependencies, for arbitrary nodes; when omitted, declared `GraphFuture` dependencies are used and plain futures and other values are leaves.
- **Returns:** `None`.
- **Raises:** `CycleError("dependency cycle detected")` when a node is reached again while it is still being visited.
- **Description:** Validate that the graph reachable from `roots` is acyclic without executing, scheduling, or mutating any node. With no `dependencies`, it walks declared `GraphFuture` dependencies; with a caller callable, it walks arbitrary nodes exactly like `iter_postorder`. It validates declared structure only; a future returned from a node body is not a declared dependency and is not walked.

## `AttemptPolicy`

`AttemptPolicy` is the policy half of the one front (`GraphFuture`). It is a frozen value object bundling the attempt options: `AttemptPolicy(timeout=None, retries=0, retry_delay=0.0, on_attempt=None)`. It is re-exported from the `sequence_extensions.futures` package root and the umbrella; its module path is `sequence_extensions.futures.policy`.

- **Fields:** `timeout` — seconds one attempt may run; `None` for no limit. In thread mode the attempt runs through `run_with_timeout` and cannot be stopped; in process mode (`process=True` on the node) the child is killed. `retries` — extra attempts after the first; `0` means one attempt. `retry_delay` — seconds to wait between attempts; the wait wakes on cancel. `on_attempt(attempt, status, error, duration)` — called once per attempt; `attempt` is 1-based, `status` is one of `"ok"`, `"error"`, `"timeout"`, or `"cancelled"`, `error` is the failure or `None`, and `duration` is monotonic seconds. An exception raised by the callback is swallowed.
- **Raises:** at construction, `ValueError` for a non-positive or non-finite `timeout`, a negative `retries`, or a negative or non-finite `retry_delay`; `TypeError` for a non-callable `on_attempt`.
- **Description:** `GraphFuture(fn, a, b, policy=AttemptPolicy(timeout=3, retries=2, on_attempt=cb))` is the bundled form; the flat `timeout=`/`retries=`/`retry_delay=`/`on_attempt=` keywords are sugar for it (pass one or the other, not both). The node's attempt bookkeeping is exactly-once: a cancel racing a finished attempt reports one `cancelled` or one real status, never both.

### Private modules

The object modules are the module paths `node` (the `GraphFuture` node), `pool` (evaluation), and `policy` (`AttemptPolicy`, its validators, and `AttemptPolicy.resolve`). The rest of the implementation lives in the private `sequence_extensions.futures._internal` subpackage, in single-purpose modules whose helpers are static methods on one owner class: `attempt` (`Attempt.report_attempt`, `AttemptClaim` — shared exactly-once attempt bookkeeping for both engines), `thread_attempt` (`ThreadAttempt` — the thread-mode attempt engine for timeout, retries, reporting), `process` (`ProcessAttempt` — the child-process attempt engine with `ProcessAttempt.start` and `ProcessAttempt.node_body`, one `spawn` child per attempt, SIGTERM then SIGKILL, EOF/timeout detection), `child` (`ChildProcess` — child-side IPC, spawn entry point, and termination), `scheduling` (`PoolScheduling` in `_internal/scheduling.py` — ensure evaluation from current state, single-flight joins and cached results, callback wiring, returned-work scheduling, revision-change detection, and selective re-evaluation of changed targets and dependents), `resolution` (`Resolution` in `_internal/resolution.py` — pool-side recursive resolution of returned `GraphFuture`/plain `Future` chains, wait-edge cycle guards, and resolved dependency materialization), `chaining` (`Chaining` — `complete_result`, `forward_result`, `forward_process` settling a node with the exact body result and recording a returned edge, and copying a future or process outcome into a node's future), `lifecycle` (`Lifecycle` — `fire`, `start`, `end` for the `on_start`/`on_error`/`on_end` hooks), `arguments` (`Arguments` — `reject_reserved`, `build_arguments`, `dependencies_of`, `merge_named`, `reset_named` for reserved names, positional layout, dependency discovery, named overrides and resets), `settlement` (`Settlement` — `finish_cancelled`, `normalise_exception`, `settle_exception`, `settle_result`, `forward_settlement` for exception normalisation, once-only settlement, result/exception forwarding), `timeout` (`TimedRun.run_with_timeout`), `errors_as_values` (`ErrorValue.wrap`), `containers` (`Containers` — `default_resolve`, `resolve_containers`, `collect`), `fanout` (`Fanout` — `cancel_pending`, `wait_all_ignoring_errors`), `traversal` (`Traversal` — `iter_postorder`, `graph_dependencies`, `reachable_nodes`, `dependency_graph`, `validate` for the deterministic post-order walk and non-executing cycle check), `errors`. Policy resolution lives on `AttemptPolicy.resolve`; there is no separate `policy_resolution` module. None of the `_internal` modules are importable surface; the public surface is the package root, the umbrella, and the module paths `node`, `pool`, `policy`, `mechanics`, and `shape`.

## Module: `mechanics`

`sequence_extensions.futures.mechanics` is a module path: the generic
mechanics of working with `concurrent.futures.Future`, with no policy, run log,
or run identity, plus this package's settlement rule so it has exactly one
importable home. It imports the standard library plus that rule, and nothing
from `sequence_extensions.flow`. Its eleven names are module-level aliases to
their owner static methods and are listed in `mechanics.__all__` (no internal
owner class is exported from this public surface); they are not in the facade
`__all__` (which has seven names), the package root, or the umbrella.
`normalise_exception` and `settle_exception` are re-exported here, and the
module-level `settle_result` stays here rather than in the facade because its
receiver is a plain `concurrent.futures.Future`; the node-level twin is
`GraphFuture.settle_result`.


### `normalise_exception`

```python
def normalise_exception(exc) -> Exception
```

- **Parameters:** `exc` — the exception to normalise.
- **Returns:** `Exception` — `exc` itself when it is an `Exception`, otherwise a `RuntimeError` naming the original type and message.
- **Raises:** nothing.
- **Description:** Keep a `BaseException` (`SystemExit`, `KeyboardInterrupt`) from crossing a future boundary as a raw base exception. Public by design; the reason is owned by [Futures public interface](/packages/futures/docs/breakdown/02-architecture/public-interface.md).

### `settle_exception`

```python
def settle_exception(future, exc) -> None
```

- **Parameters:** `future` — any `concurrent.futures.Future`; `exc` — the exception to settle it with.
- **Returns:** `None`.
- **Raises:** nothing; a done or cancelled future is left untouched, and the `concurrent.futures.InvalidStateError` from the cancellation race is swallowed.
- **Description:** Settle `future` with `normalise_exception(exc)` at most once. Use it when you hold any `concurrent.futures.Future`; when you hold a `GraphFuture`, call its `settle_exception(exc)` instead. Public by design; the reason is owned by [Futures public interface](/packages/futures/docs/breakdown/02-architecture/public-interface.md).

### `ErrorValue`

```python
@dataclass(frozen=True)
class ErrorValue
```

- **Fields:** `type` (`str`) — the exception class name; `message` (`str`) — `str(exc)`.
- **Returns:** nothing (data type).
- **Raises:** nothing.
- **Description:** A small frozen, picklable value representing a converted `Exception`, returned by `errors_as_values` when no `on_error` is given.

### `TimedRun`

```python
@dataclass(frozen=True)
class TimedRun
```

- **Parameters:** none. Built by `run_with_timeout` with `value` (the body's return value), `error` (the `BaseException` it raised), and `timed_out` (`bool`, default `False`); exactly one state applies.
- **Returns:** nothing (data type).
- **Raises:** nothing.
- **Description:** One daemon-thread run's outcome. `succeeded` is `True` for a returned value, `failed` is `True` for a raised error, `timed_out` is a field, and `state` names the outcome as `"ok"`, `"error"`, or `"timed_out"`.

### `run_with_timeout`

```python
def run_with_timeout(target, timeout, *, thread_name="futures-timeout") -> TimedRun
```

- **Parameters:** `target` — the zero-argument callable to run; `timeout` — seconds to join before declaring the run timed out; `thread_name` (keyword-only `str`, default `"futures-timeout"`) — the daemon thread's name.
- **Returns:** `TimedRun` — `value` when the body returned, `error` when it raised, `timed_out` when it outlived the budget; the fields not in play stay `None`/`False`.
- **Raises:** nothing from the call itself; an error is reported in `TimedRun.error`.
- **Description:** Run `target` on a daemon thread and join it with `timeout`. A timed-out body is not stopped — a thread cannot be preempted, so it may still land its side effects after the verdict; that limitation is why the process attempt engine exists, because a child process is what a deadline can really kill.

### `errors_as_values`

```python
def errors_as_values(fn, *, on_error=None)
```

- **Parameters:** `fn` — the callable to wrap; `on_error` (keyword-only, optional) — callable mapping a caught `Exception` to the returned value.
- **Returns:** a callable with `fn`'s visible metadata that returns `fn`'s result on success; on a raised `Exception` it returns `on_error(exc)` when given, otherwise `ErrorValue(type=type(exc).__name__, message=str(exc))`.
- **Raises:** `TypeError` at construction when `fn` or `on_error` is not callable; a `BaseException` that is not an `Exception` (for example `SystemExit` or `KeyboardInterrupt`) propagates, matching the library's normalisation rule; an exception raised by `on_error` propagates.
- **Description:** Convert a raised `Exception` into a returned value. Module-level only, exported from `mechanics.__all__` and not from the facade.

### `settle_result`

```python
def settle_result(future, value) -> bool
```

- **Parameters:** `future` — any `concurrent.futures.Future`; `value` — the value to settle it with.
- **Returns:** `bool` — `True` when the result was set by this call, `False` when the future was already done.
- **Raises:** nothing; a done or cancelled future is left untouched, and the `concurrent.futures.InvalidStateError` from the cancellation race is swallowed.
- **Description:** Settle `future` with `value` at most once, the value-side twin of `settle_exception` and used beside it by `forward_settlement`. No exception normalisation is applied, because a value is not an exception. Module-level only; it is not in the facade.

### `forward_settlement`

```python
def forward_settlement(source, target)
```

- **Parameters:** `source` — the future whose settlement is forwarded; `target` — the future that receives it.
- **Returns:** `target`, for chaining.
- **Raises:** nothing.
- **Description:** Settle `target` with `source`'s outcome when `source` settles, exactly once: a cancelled source cancels the target, a raised source settles the target's exception, and a result becomes the target's result. A `BaseException` from the source crosses as the ordinary exception `settle_exception` produces. A target that settled first keeps its settlement, and the cancellation race is swallowed.

### `cancel_pending`

```python
def cancel_pending(futures) -> int
```

- **Parameters:** `futures` — an iterable of futures.
- **Returns:** `int` — how many were actually cancelled.
- **Raises:** nothing.
- **Description:** Cancel every not-done future in `futures`. Already-done futures are skipped, and a future that settles while the cancel is attempted is skipped without raising.

### `resolve_containers`

```python
def resolve_containers(structure, *, resolve=None)
```

- **Parameters:** `structure` — a nested `Mapping`/`list`/`tuple`/`set`/`frozenset` of leaves and plain values; `resolve` (keyword-only, optional) — a callable applied to each non-container leaf.
- **Returns:** the same container shape with every leaf replaced by `resolve(leaf)`. `list` stays a list; a `tuple` stays a tuple, and a namedtuple or a tuple subclass whose constructor accepts the item sequence is rebuilt as its own type, falling back to a plain tuple when that construction fails; `set` and `frozenset` keep their type; any `Mapping`, including a non-dict one such as `MappingProxyType`, becomes a plain `dict`.
- **Raises:** whatever the resolver raises — by default a future's own exception, including `concurrent.futures.CancelledError`; it propagates.
- **Description:** Rebuild a container shape from futures that have already been submitted. The default resolver is `Future.result()` for a `concurrent.futures.Future` and the value itself for any other leaf, so `GraphFuture` is not resolved; a given `resolve` replaces that hook and is called exactly once per non-container leaf. Values are walked and keys are not, so a dict key is never resolved. Traversal order is deterministic for mappings (insertion order) and sequences (item order); a `set` or `frozenset` has no meaningful iteration order, so which of its members is resolved first is unspecified and must not be relied on.

### `wait_all_ignoring_errors`

```python
def wait_all_ignoring_errors(futures) -> None
```

- **Parameters:** `futures` — an iterable of futures.
- **Returns:** `None`.
- **Raises:** nothing; failures and cancellations are swallowed.
- **Description:** Wait for every future to settle. The swallow is deliberate: the caller has already recorded each failure elsewhere (a run log, a verdict) and only needs everything settled before it returns.

## Module: `shape`

`sequence_extensions.futures.shape` is a module path: a read-only snapshot of a
graph's declared and runtime shape, with no policy, executor, or run log. Its
three names (`Edge`, `GraphShape`, `snapshot`) are module-level and listed in
`shape.__all__` (`snapshot` is an alias to `GraphShape.snapshot`); the same
three names are re-exported from the `sequence_extensions.futures` package root
(whose facade `__all__` has seven names) and are not re-exported from the
umbrella.

### `Edge`

```python
@dataclass(frozen=True)
class Edge
```

- **Fields:** `source` (`GraphFuture`) — the node with the edge; `target` (`GraphFuture`) — the node it depends on or returns; `kind` (`Literal["declared", "returned"]`) — `declared` for an argument dependency, `returned` for a body-returned `GraphFuture` recorded at run time.
- **Returns:** nothing (data type).
- **Raises:** nothing.
- **Description:** One edge from `source` to `target`: `source` depends on (or returns) `target`. `render` and `to_dict` invert the pair to dataflow order, dependency `->` dependent.

### `GraphShape`

```python
@dataclass(frozen=True)
class GraphShape
```

- **Fields:** `roots` (`tuple[GraphFuture, ...]`) — the snapshot's roots; `nodes` (`tuple[GraphFuture, ...]`) — every reachable node in post-order; `edges` (`tuple[Edge, ...]`) — declared edges first per node, then the node's `returned` edge.
- **Returns:** nothing (data type).
- **Raises:** nothing.
- **Description:** A deterministic, read-only snapshot of a graph, with `dependents`, `to_dict`, and `render` views; none of its views execute or start an evaluation.

### `GraphShape.dependents`

```python
@property
def dependents(self) -> dict[GraphFuture, tuple[GraphFuture, ...]]
```

- **Parameters:** none.
- **Returns:** a map from each `target` to its dependents, in edge order.
- **Raises:** nothing.
- **Description:** The reverse view of `edges`.

### `GraphShape.to_dict`

```python
def to_dict(self) -> dict
```

- **Parameters:** none.
- **Returns:** a deterministic, JSON-friendly dict: `roots` is a list of node indices in root order; `nodes` lists entries with `index`, `name`, and `function`; `edges` lists entries with `source` (dependency index), `target` (dependent index), and `kind` (`"declared"` or `"returned"`), in dataflow order.
- **Raises:** nothing.
- **Description:** Serialize the snapshot without executing or starting an evaluation. Edge indices follow dataflow direction: `Edge.target` becomes `source` (the dependency) and `Edge.source` becomes `target` (the dependent).

### `GraphShape.render`

```python
def render(self) -> str
```

- **Parameters:** none.
- **Returns:** deterministic, zero-dependency ASCII text: a `nodes:` block listing `[index] name (function)` with `[root]` where applicable in post-order, then an `edges:` block listing `dependency -> dependent [kind]`; duplicate names carry `#index`, names with whitespace or control characters are quoted and escaped, and no memory addresses appear.
- **Raises:** nothing.
- **Description:** Render the snapshot without executing or starting an evaluation. Edges print `Edge.target -> Edge.source`, so the arrow reads dependency `->` dependent; a returned inner node renders as `inner -> outer [returned]`.

### `snapshot`

```python
def snapshot(roots) -> GraphShape
```

- **Parameters:** `roots` — one `GraphFuture` or an iterable of root nodes, walked in order.
- **Returns:** `GraphShape` — nodes in post-order (leaves first, declared argument order, diamonds once).
- **Raises:** `CycleError("dependency cycle detected")` for a cyclic graph.
- **Description:** Snapshot the graph rooted at `roots`. Declared edges are read from the current declared dependencies, and the last returned edge recorded when a node body returned a `GraphFuture` is shown alongside them (recorded at body settlement, even while that returned work is still pending); a snapshot taken before that node returns shows the declared picture only. A revision change (override or reset) is detected on the next evaluation, which re-runs the affected path and records any new returned edge, so a fresh snapshot omits the old one. Plain `concurrent.futures.Future` dependencies and plain returned futures are not graph nodes and never appear. Snapshots never execute, resolve, or start an evaluation.
