# futures — reference

This file owns per-method signatures, parameters, return values, and raised
errors only. The public surface and import paths are owned by
[Futures public interface](/packages/futures/docs/breakdown/02-architecture/public-interface.md);
scheduling, lifetime, chaining, and cancellation semantics are owned by
[Futures library mechanics](/packages/futures/docs/breakdown/02-architecture/graph-substrate.md).
Runnable usage lives in the small example functions under
[`packages/futures/examples/`](/packages/futures/examples/README.md), with
`packages/futures/examples/cli.py` as the command-line runner, and
verification lives in `packages/futures/tests/`.

## API reference

`GraphFuture`, `AttemptPolicy`, and `GraphPool` live on the module paths
`sequence_extensions.futures.node`, `.policy`, and `.pool` respectively, and
are re-exported from the `sequence_extensions.futures` package root. That root
exports nine names: the three objects, three error types, and `Edge`,
`GraphShape`, and `snapshot`. The `mechanics` module path carries the generic
helpers; the `shape` module path carries the shape snapshot names, which are
also re-exported from the package root (not from the umbrella).

## `GraphFuture`

`class GraphFuture` — one node in the dependency graph.

`GraphFuture` is future-like, not a `concurrent.futures.Future`: `isinstance` is false and `concurrent.futures.wait`/`as_completed` reject it. It implements `result`, `exception`, `done`, `cancelled`, `cancel`, and `add_done_callback`; the wait parameter is named `wait_timeout`, and `add_done_callback` passes the node's underlying `concurrent.futures.Future` to the callback, not the node.

Direct assignment to `function`, `arguments`, and `dependencies` is rejected with `AttributeError` once a pool binds the node. `override(**named)` is the named-argument operation: it merges named values and recomputes dependencies before bind, and after bind it applies the merge to the target and selectively invalidates its same-pool dependents. `override_arguments` and `reset_arguments` remain the pre-bind wholesale replace and restore operations. `graph` renders the reachable shape; `run` executes the node inline without a pool. `name` is settable through `set_name`; `future` is the underlying settlement handle used by a dispatch hook.

### Static methods

`GraphFuture.is_dependency`, `GraphFuture.iter_postorder`, and `GraphFuture.dependency_graph` are the graph helpers. They are the only spelling — there is no module-level twin — so a caller who imports only `GraphFuture` and `GraphPool` reaches the common call surface. The settlement helpers live on the [`mechanics` module path](#module-mechanics).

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
  - `on_start` (`Callable | None`, default `None`) — fired once when the node begins executing (its first attempt), before the body is called; not called for a pending node cancelled before dispatch. Called as `on_start(node)`; an exception raised by the callback is swallowed.
  - `on_end` (`Callable | None`, default `None`) — fired once when the node settles (success, failure, or cancellation), called as `on_end(node)`; an exception raised by the callback is swallowed.
  - `on_error` (`Callable | None`, default `None`) — fired once when the node settles with an exception, called as `on_error(node, error)` immediately before `on_end`; not called for cancellation; an exception raised by the callback is swallowed.
  - `guard` (`Callable | None`, default `None`) — invoked as `guard(future)` before `result()` blocks on a not-yet-done node; it may raise to reject the wait (the flow layer uses this for its in-body deadlock guard).
- **Returns:** nothing (constructor).
- **Raises:** `TypeError` when no function is supplied or `on_attempt`/`on_start`/`on_end`/`on_error`/`guard` is not callable; `ValueError` for a non-positive or non-finite `timeout`, a negative `retries`, or a negative or non-finite `retry_delay`.
- **Description:** Create a node; `GraphFuture` values among the arguments become dependencies. With all attempt options at their defaults the node runs the direct single-attempt path as before.

### `result`

```python
def result(self, wait_timeout=None)
```

- **Parameters:** `wait_timeout` (optional) — seconds to wait before giving up.
- **Returns:** the node's result (or the forwarded result of a chained inner graph).
- **Raises:** `UnboundNodeError` (a `RuntimeError`) when the node is not bound to a pool and is not done; `TimeoutError` on `wait_timeout` expiry; `concurrent.futures.CancelledError` when the node was cancelled (directly or because a dependency failed); the node function's exception propagates (`SystemExit`/`KeyboardInterrupt` arrive wrapped in `RuntimeError`).
- **Description:** Block until the node's result is available and return it.

### `run`

```python
def run(self)
```

- **Parameters:** none.
- **Returns:** the node's result (or the forwarded result of a chained inner graph).
- **Raises:** `AlreadyBoundError` (a `ValueError`) when the node is bound to a pool; the node function's exception propagates (`SystemExit`/`KeyboardInterrupt` arrive wrapped in `RuntimeError`); `UnboundNodeError` (a `RuntimeError`) when the node returns a `GraphFuture` and no pool is bound to chain it.
- **Description:** Execute the node inline and return its result. No pool is involved: the body runs on the calling thread (`process=True` still spawns a child), and the node stays unbound, leaving `pool`-style freeze and ownership semantics alone. A not-yet-done node fires `guard` before blocking, matching `result()`. Except for `run()` itself, a standalone node settled by `run()` behaves like any other node: lifecycle hooks fire, and a node that returns a `GraphFuture` needs a bound pool to bind it.

### `graph`

```python
def graph(self) -> str
```

- **Parameters:** none.
- **Returns:** `str` — deterministic ASCII rendering of the shape reachable from this node, equal to `GraphShape.snapshot(self).render()`.
- **Raises:** `CycleError("dependency cycle detected")` for a cyclic graph.
- **Description:** Render the node's reachable graph without executing or binding any node. The text lists nodes in post-order with index, name, function name, and a `[root]` marker, then edges in dataflow direction (dependency `->` dependent) with their `declared`/`returned` kinds; duplicate names get a `#index` suffix, unsafe names are quoted and escaped, and no memory addresses appear.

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
- **Description:** Cancel this node; idempotent. A pending node is cancelled before dispatch and never runs. A running node ends cancelled immediately: in process mode the node's process attempt is cancelled and its child killed; in thread mode a per-node cancel flag is set, no further retries run, a `retry_delay` wait wakes, and a late attempt result is discarded while the worker stays occupied until the body returns. Dependents cancel through the dependency cascade; upstream nodes are untouched. After the node is done it has no effect.

### `override`

```python
def override(self, **named) -> "GraphFuture"
```

- **Parameters:** `named` — keyword values merged into the node's arguments by callable parameter name. A positional parameter replaces its existing positional slot; a positional-or-keyword slot is replaced in place or added as a keyword; keyword-only and `**kwargs` names are accepted; a positional-only name uses an existing slot or the next free positional slot; an uninspectable callable receives names as keywords.
- **Returns:** `GraphFuture` — `self`, for chaining.
- **Raises:** `TypeError` for a reserved option name (`process`, `policy`, `timeout`, `retries`, `retry_delay`, `on_attempt`, `on_start`, `on_end`, `on_error`, `guard`), an unknown parameter when the callable has no `**kwargs`, or a positional-only parameter with no matching slot; after bind, `RuntimeError` when the target or an invalidated dependent is in-flight (started and not settled) or the bound pool tracking is invalid, before any state changes.
- **Description:** Merge `named` values into `arguments`. Before a pool binds the node this is a merge only: dependencies are recomputed from the merged arguments. After a pool owns the node, the merge is applied to the target and the target plus every transitive dependent in the same pool — following declared and returned edges — is reset so the next `pool.result(...)` re-runs only that invalidated path; settled upstream nodes are untouched and not re-run. Each reset bumps the node's evaluation epoch so stale callbacks or completions from the previous run are ignored, and clears the returned-future record so a fresh snapshot after the re-run shows the new returned edge instead of the old one. Legacy `override_arguments` (wholesale replace) and `reset_arguments` (restore construction arguments) remain pre-bind-only operations.

### `override_arguments`

```python
def override_arguments(self, *args, **kwargs) -> "GraphFuture"
```

- **Parameters:** `*args` / `**kwargs` — the replacement arguments, with the same rules as the constructor.
- **Returns:** `GraphFuture` — `self`, for chaining.
- **Raises:** `TypeError` for a reserved argument name (`process`, `policy`, `timeout`, `retries`, `retry_delay`, `on_attempt`, `on_start`, `on_end`, `on_error`, `guard`); `AlreadyBoundError` (a `ValueError`) once a pool claimed the node.
- **Description:** Legacy wholesale replacement: replace `arguments` wholesale and recompute `dependencies`, so dependency substitution uses the new values. Wholesale replacement, not a merge: pass the complete argument set. Valid only before a pool binds the node; use `override` for named merge and post-bind selective rerun.

### `reset_arguments`

```python
def reset_arguments(self) -> "GraphFuture"
```

- **Parameters:** none.
- **Returns:** `GraphFuture` — `self`, for chaining.
- **Raises:** `AlreadyBoundError` (a `ValueError`) once a pool claimed the node.
- **Description:** Legacy wholesale restore: restore the construction-time arguments, recomputing `dependencies`. Undoes `override_arguments` wholesale — including dependencies re-derived from the default values. Valid only before a pool binds the node; use `override` for named changes on a bound node.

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
- **Description:** Materialise this node's arguments for execution; part of the supported subclass contract for a dispatching pool (see [Subclass dispatch hooks](#subclass-dispatch-hooks)).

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
def result(self, graph_future: GraphFuture, wait_timeout=None)
```

- **Parameters:** `graph_future` (`GraphFuture`) — the graph node to evaluate; `wait_timeout` (optional) — seconds to wait.
- **Returns:** the result of `graph_future` (the whole reachable graph is evaluated).
- **Raises:** `CycleError("dependency cycle detected")` on cyclic graphs; `AlreadyBoundError` if a reachable node is already bound to another pool; `TimeoutError` on wait expiry; `concurrent.futures.CancelledError` when `graph_future` or a dependency was cancelled; exceptions raised by node functions propagate.
- **Description:** Evaluate the graph reachable from `graph_future` and return its result.

### `bind`

```python
def bind(self, graph_future: GraphFuture, *, dispatch: bool = True) -> None
```

- **Parameters:** `graph_future` (`GraphFuture`) — the graph node to bind; `dispatch` (keyword-only `bool`, default `True`) — submit ready nodes for execution.
- **Returns:** nothing.
- **Raises:** `CycleError("dependency cycle detected")` on cyclic graphs; `AlreadyBoundError` if a reachable node is already bound to another pool.
- **Description:** Bind the graph reachable from `graph_future` without reading any result. With `dispatch=True` (the default) every ready node is also submitted. With `dispatch=False` the bind is claim-only: it claims and wires the reachable nodes and records them on the pool, still raises on a cycle, but creates no executor and schedules nothing; the recorded nodes stay unscheduled and a later dispatch-enabled `bind(graph_future)` still runs them. Prefer it when only the graph shape and ownership are wanted, as in a construct-only plan pass.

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

### `close`

```python
def close(self) -> None
```

- **Parameters:** none.
- **Returns:** nothing.
- **Raises:** nothing directly.
- **Description:** Shut down the pool: cancel its pending nodes and stop the executor. Idempotent and terminal; a closed pool cannot be entered or used again. Equivalent to the context-manager exit, for callers that do not use `with`.

### Subclass dispatch hooks

Supported subclass contract, not public names. These five hooks are stable across minor releases and covered by the contract tests; a subclass may override them. Everything under `_internal` is internal.

`schedule_node` is the base method that locks, handles shutdown, ensures the executor, and calls `submit_to_executor`; a dispatch failure is settled on the node. `resolve_arguments` (above) and `settle_exception` (below) are part of the same contract.

```python
def ensure_executor(self) -> None
def submit_to_executor(self, node, executor) -> None
def settle_exception(self, exc) -> None
```

- **`ensure_executor`:** create the executor and store it in `self._executor`. The default creates a bounded `ThreadPoolExecutor`.
- **`submit_to_executor`:** hand a ready `node` to `executor`; default `executor.submit(node._run)`. It must settle `node.future` exactly once and must not raise.
- **`settle_exception`:** takes `exc`, the exception that failed the node, and settles this node's future with it exactly once; a done or cancelled future is left untouched, and the `concurrent.futures.InvalidStateError` from the cancellation race is swallowed. A `BaseException` (`SystemExit`, `KeyboardInterrupt`) is wrapped as `RuntimeError`. Flow calls it as `node.settle_exception(exc)` for cancellation and bind races. Use it when you hold a `GraphFuture`; when you hold any `concurrent.futures.Future`, call the module-level `settle_exception(future, exc)` instead.

---

## Named error types

Each is a public subclass of the builtin it replaced, so a handler written against `ValueError` or `RuntimeError` keeps working while a precise handler can name the cause.

| Type | Builtin base | Raised when |
| --- | --- | --- |
| `CycleError` | `ValueError` | The declared graph is cyclic: a node is reached again while it is still being visited (`iter_postorder`, `dependency_graph`, `GraphPool.bind`/`.result`). |
| `AlreadyBoundError` | `ValueError` | A node reachable from a bind is already owned by a different `GraphPool`. |
| `UnboundNodeError` | `RuntimeError` | `GraphFuture.result()` is read before any pool bound the node. |

`TypeError` (no function supplied), `TimeoutError` (wait expiry), `concurrent.futures.CancelledError` (cancelled node), and a plain `ValueError` (invalid `max_workers`) remain builtins.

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
- **Description:** Map each reachable node to its direct graph dependencies; plain `concurrent.futures.Future` dependencies are omitted, and a future returned from a node body is chained at run time and not listed.

## `AttemptPolicy`

`AttemptPolicy` is the policy half of the one front (`GraphFuture`). It is a frozen value object bundling the attempt options: `AttemptPolicy(timeout=None, retries=0, retry_delay=0.0, on_attempt=None)`. It is re-exported from the `sequence_extensions.futures` package root and the umbrella; its module path is `sequence_extensions.futures.policy`.

- **Fields:** `timeout` — seconds one attempt may run; `None` for no limit. In thread mode the attempt runs through `run_with_timeout` and cannot be stopped; in process mode (`process=True` on the node) the child is killed. `retries` — extra attempts after the first; `0` means one attempt. `retry_delay` — seconds to wait between attempts; the wait wakes on cancel. `on_attempt(attempt, status, error, duration)` — called once per attempt; `attempt` is 1-based, `status` is one of `"ok"`, `"error"`, `"timeout"`, or `"cancelled"`, `error` is the failure or `None`, and `duration` is monotonic seconds. An exception raised by the callback is swallowed.
- **Raises:** at construction, `ValueError` for a non-positive or non-finite `timeout`, a negative `retries`, or a negative or non-finite `retry_delay`; `TypeError` for a non-callable `on_attempt`.
- **Description:** `GraphFuture(fn, a, b, policy=AttemptPolicy(timeout=3, retries=2, on_attempt=cb))` is the bundled form; the flat `timeout=`/`retries=`/`retry_delay=`/`on_attempt=` keywords are sugar for it (pass one or the other, not both). The node's attempt bookkeeping is exactly-once: a cancel racing a finished attempt reports one `cancelled` or one real status, never both.

### Private modules

The object modules are the module paths `node` (the `GraphFuture` node), `pool` (scheduling), and `policy` (`AttemptPolicy`, its validators, and `AttemptPolicy.resolve`). The rest of the implementation lives in the private `sequence_extensions.futures._internal` subpackage, in single-purpose modules whose helpers are static methods on one owner class: `attempt` (`Attempt.report_attempt`, `AttemptClaim` — shared exactly-once attempt bookkeeping for both engines), `thread_attempt` (`ThreadAttempt` — the thread-mode attempt engine for timeout, retries, reporting), `process` (`ProcessAttempt` — the child-process attempt engine with `ProcessAttempt.start` and `ProcessAttempt.node_body`, one `spawn` child per attempt, SIGTERM then SIGKILL, EOF/timeout detection), `child` (`ChildProcess` — child-side IPC, spawn entry point, and termination), `binding` (`PoolBinding` — `wire_node`, `on_dep_done`, `submit_node`, `bind_returned`, `bind_graph`, and `override_node` claiming reachable nodes, wiring callbacks, and applying post-bind override invalidation), `chaining` (`Chaining` — `complete_result`, `forward_result`, `forward_process` forwarding returned and process outcomes into a node's future), `lifecycle` (`Lifecycle` — `fire`, `start`, `end` for the `on_start`/`on_error`/`on_end` hooks), `arguments` (`Arguments` — `reject_reserved`, `build_arguments`, `dependencies_of`, `merge_named` for reserved names, positional layout, dependency discovery, named overrides), `settlement` (`Settlement` — `finish_cancelled`, `normalise_exception`, `settle_exception`, `settle_result`, `forward_settlement` for exception normalisation, once-only settlement, result/exception forwarding), `timeout` (`TimedRun.run_with_timeout`), `errors_as_values` (`ErrorValue.wrap`), `containers` (`Containers` — `default_resolve`, `resolve_containers`, `collect`), `fanout` (`Fanout` — `cancel_pending`, `wait_all_ignoring_errors`), `traversal` (`Traversal` — `iter_postorder`, `graph_dependencies`, `reachable_nodes`, `dependency_graph` for the deterministic post-order walk), `errors`. Policy resolution lives on `AttemptPolicy.resolve`; there is no separate `policy_resolution` module. None of the `_internal` modules are importable surface; the public surface is the package root, the umbrella, and the module paths `node`, `pool`, `policy`, `mechanics`, and `shape`.

## Module: `mechanics`

`sequence_extensions.futures.mechanics` is a module path: the generic
mechanics of working with `concurrent.futures.Future`, with no policy, run log,
or run identity, plus this package's settlement rule so it has exactly one
importable home. It imports the standard library plus that rule, and nothing
from `sequence_extensions.flow`. Its eleven names are module-level aliases to
their owner static methods and are listed in `mechanics.__all__` (no internal
owner class is exported from this public surface); they are not in the facade
`__all__` (which has nine names), the package root, or the umbrella.
`normalise_exception` and `settle_exception` are re-exported here, and
`settle_result` stays here rather than in the facade because its receiver is a
plain `concurrent.futures.Future`.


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
(whose facade `__all__` has nine names) and are not re-exported from the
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
- **Description:** A deterministic, read-only snapshot of a graph, with `dependents`, `to_dict`, and `render` views; none of its views execute or bind a node.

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
- **Description:** Serialize the snapshot without executing or binding any node. Edge indices follow dataflow direction: `Edge.target` becomes `source` (the dependency) and `Edge.source` becomes `target` (the dependent).

### `GraphShape.render`

```python
def render(self) -> str
```

- **Parameters:** none.
- **Returns:** deterministic, zero-dependency ASCII text: a `nodes:` block listing `[index] name (function)` with `[root]` where applicable in post-order, then an `edges:` block listing `dependency -> dependent [kind]`; duplicate names carry `#index`, names with whitespace or control characters are quoted and escaped, and no memory addresses appear.
- **Raises:** nothing.
- **Description:** Render the snapshot without executing or binding any node. Edges print `Edge.target -> Edge.source`, so the arrow reads dependency `->` dependent; a returned inner node renders as `inner -> outer [returned]`.

### `snapshot`

```python
def snapshot(roots) -> GraphShape
```

- **Parameters:** `roots` — one `GraphFuture` or an iterable of root nodes, walked in order.
- **Returns:** `GraphShape` — nodes in post-order (leaves first, declared argument order, diamonds once).
- **Raises:** `CycleError("dependency cycle detected")` for a cyclic graph.
- **Description:** Snapshot the graph rooted at `roots`. Declared edges are always visible (they freeze at bind). Returned edges are visible only after the returning node's body ran; a snapshot taken before that shows the declared picture only. After a post-bind override resets a returning node, its next run records the new returned edge and a fresh snapshot omits the old one. Plain `concurrent.futures.Future` dependencies and plain returned futures are not graph nodes and never appear.
