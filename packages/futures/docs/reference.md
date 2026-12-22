# futures — public API reference

`sequence_extensions.futures` has three public surfaces plus value types. The
package requires Python >= 3.11 and no runtime dependencies.

## Public names

```python
from sequence_extensions.futures import (
    AttemptPolicy,
    BusyStepError,
    CycleError,
    Edge,
    Evaluation,
    FailureOrigin,
    GraphShape,
    RecursiveFuture,
    RecursiveGraph,
    RecursivePool,
    UnavailableInputError,
    dependency_graph,
    iter_postorder,
    snapshot,
    unpack,
    validate,
)
```

Public modules:

- `recursive_future.py` — `RecursiveFuture`, `AttemptPolicy`, `UnavailableInputError`, `unpack`
- `recursive_graph.py` — `RecursiveGraph`, `GraphShape`, `Edge`, `FailureOrigin`,
  `snapshot`, `iter_postorder`, `dependency_graph`, `validate`, `CycleError`
- `recursive_pool.py` — `RecursivePool`, `Evaluation`, `BusyStepError`

The old `node`, `pool`, `policy`, `shape`, and `mechanics` public module paths
are removed. `mechanics` helpers are gone; `normalise_exception` is private
core behaviour. Containers are opaque values: use `unpack` (below) for
list-like futures fan-in; shape-preserving container substitution belongs to a
caller-owned layer.

## `RecursiveFuture` — one step

```python
RecursiveFuture(
    function, *args,
    process=False,
    policy=None,
    timeout=None,
    retries=0,
    retry_delay=0.0,
    on_attempt=None,
    on_start=None,
    on_end=None,
    on_error=None,
    on_resolved=None,
    guard=None,
    **kwargs,
)
```

`AttemptPolicy(timeout=None, retries=0, retry_delay=0.0, on_attempt=None)` is
the frozen attempt configuration; flat options and `policy=` are mutually
exclusive. `on_attempt(attempt, status, error, duration)` reports each attempt
(`"ok"`, `"error"`, `"timeout"`, `"cancelled"`); public callback failures are
isolated. Lifecycle hooks `on_start(step)`, `on_end(step)`, and
`on_error(step, error)` are likewise wrapped so hook exceptions do not alter the
run; `guard(step)` runs before a not-yet-done `result()`/`exception()` blocks and
may raise to reject the wait. `on_resolved(step, status, value, error, origin)`
fires once per node per pool `Evaluation` when that node's resolved outcome
commits: `status` is `"ok"` with the resolved `value` (returned work followed),
`"error"` with the normalized `error`, or `"cancelled"` with `error=None`;
`origin` is the public `FailureOrigin` behind a failure or cancellation cause,
else `None`. It fires outside the evaluation lock after outcome delivery,
exceptions are swallowed, and direct `run()` never fires it. `process=True` runs
one attempt per fresh spawn child; thread-mode timeout cannot preempt the body,
process-mode timeout kills the child.

Inspection: `name`, `function`, `arguments`, `dependencies`,
`declared_dependencies`, `returned_dependency`, `policy`, `revision`,
`generation`, `failure_origin`, `parameters`, `done()`, `cancelled()`,
`succeeded()`, `result(timeout=None)`, `exception(timeout=None)`,
`add_done_callback(fn)` (callback receives the step; callback exceptions are
isolated). `policy` returns the current frozen `AttemptPolicy`. `arguments`
returns a fresh dict snapshot and `dependencies` a fresh list snapshot; mutating
the returned container does not affect the step — use the override/reset methods
to change inputs. An unrun, cleared, or invalidated step raises `RuntimeError` on
`result()`/`exception()`.

Argument introspection: `RecursiveFuture.describe_parameters(function)` returns a
tuple of fresh dict descriptors with `name`, `kind`, `type`, `has_default`,
`default`, `required`, and `positional_index`;
`RecursiveFuture.describe_call(function, *args, **kwargs)` adds `supplied`,
`value`, and `dependency`; the read-only `parameters` property returns the call
form for the step's current arguments. A supplied argument maps to its parameter
name, an unsupplied value falls back to a declared default or `None`, and a
supplied dependency value sets `dependency`. Overrides and resets update
`parameters`; uninspectable callables return an empty tuple.

Input and policy mutation (each bumps revision and invalidates the stored
outcome and failure origin on the target; input override/reset and policy
override/reset also eagerly clear cached outcomes, failure origin, and execution
refs on transitive reverse dependents across declared and recorded returned
edges):

- `override(**named)` — merge named parameters by signature.
- `reset_input(name)` — restore one parameter to construction baseline.
- `override_arguments(*args, **kwargs)` — replace arguments wholesale.
- `reset_arguments()` — restore construction arguments wholesale.
- `override_policy(*, timeout=<omitted>, retries=<omitted>, retry_delay=<omitted>)`
  — partially update the attempt policy; omitted keywords keep current values,
  explicit `timeout=None` clears the timeout, and explicit `retries`/`retry_delay`
  replace theirs. Values are validated through `AttemptPolicy`: bool is rejected;
  `timeout` must be finite > 0 or `None`; `retries` a non-negative int;
  `retry_delay` finite >= 0; invalid values raise `ValueError` and unknown
  keywords raise `TypeError`. Failed validation mutates nothing; `on_attempt` is
  preserved; returns self.
- `reset_policy()` — restore the construction-time resolved policy, including its
  original `on_attempt`; bumps revision, invalidates target outcome/failure
  origin, returns self.

`on_attempt`, lifecycle hooks, `on_resolved`, `guard`, and `process` remain
construction-only.
An execution snapshots the policy at start: a running attempt keeps its start
policy, and the next execution uses the new policy. Downstream invalidation
clears cached outcomes/failure origin/execution refs on transitive dependents
across declared and recorded returned edges, while dependents keep their
revision, old `Outcome` cells, and claims; old settled `Evaluation` results are
preserved, and running evaluations keep their start snapshots and claims (so new
evaluations can still raise `BusyStepError` until claim release). `force` and
reuse semantics are unchanged. `clear_state()` stays local: it clears the stored
outcome, cancellation intent/origin, and blocks late settlement without stopping
running work, changing inputs/declared edges, or invalidating dependents. A
mutation's failure-origin clear reaches the target and invalidated dependents;
`failure_origin` survives only while the non-success outcome is current: a failed
outcome reports `FailureOrigin(self, exception)`, a cancelled outcome reports its
propagated cause (`None` for direct cancellation), and success or no outcome
reports `None`.

Execution:

- `run()` — execute one step directly and freshly; return the exact raw result
  (including a returned future, unresolved). Plain values and settled value
  outcomes are accepted; any input future that is pending, failed, or cancelled
  raises `UnavailableInputError` without running the body. No graph scheduling.
- `cancel()` — cancel this step's exact current pending/running execution;
  returns whether it cancelled now. Cancellation and body admission have one
  atomic winner: cancellation first prevents the body, attempts, and lifecycle
  hooks. Active Python is logically cancelled without preemption or joining;
  retries stop, late settlement is discarded, and admitted lifecycle hooks stay
  balanced. An engine-spawned process child
  is terminated and reaped before cancellation returns. No current execution or
  an already-settled outcome returns false, and cancellation leaves no sticky
  state that blocks a fresh run.
- Passing another `RecursiveFuture` (or `concurrent.futures.Future`) as an
  argument declares a dependency only; it starts nothing. `RecursiveFuture` is
  not a graph view: use `RecursiveGraph` for traversal/shape/validation/origin.

## Containers and `unpack`

Containers are opaque values. Futures nested inside a `list`, `tuple`, `dict`,
`set`, or `frozenset` are not dependency edges and are never scheduled or
resolved by evaluation; a returned container is committed as one result with
the future objects still inside it. Only a top-level `RecursiveFuture` (or plain
`concurrent.futures.Future`) argument or return value forms a declared or
returned edge. Direct `run()` does not follow returned work; pool evaluation
follows returned `RecursiveFuture`/plain futures recursively.

`unpack(iterable)` returns one `RecursiveFuture` step that collects an iterable
of futures into a **list** of their resolved values in iteration order:

```python
from sequence_extensions.futures import RecursiveFuture, RecursivePool, unpack

# 1. Collect a list of futures directly.
values = pool.result(unpack([build_a(), build_b()]))

# 2. Return the collector from a step body.
producer = RecursiveFuture(lambda: [build_a(), build_b()])
consumer = RecursiveFuture(lambda items: unpack(items))
# or use unpack itself as the step over a producer returning a container:
consumer = RecursiveFuture(unpack, producer)
```

Guidelines:

- Use `unpack` for list/tuple-like fan-in. It does not recurse into nested
  containers; nest `unpack(unpack([...]))` calls or write one collect step.
- For `dict`/`set` shapes, write an explicit collect step that receives the
  keys/template and the futures as separate arguments; do not expect a container
  argument to become edges automatically.
- `unpack` is the futures-level list collector and can be returned from a step
  body when a plain futures list collector is wanted.
- Never rely on a future stored inside a container running indirectly: if it
  should run, expose it through `unpack`, as a declared argument, or as the
  step's returned future.

## `RecursiveGraph` — read-only relationships

`RecursiveGraph(roots, *, dependencies=None)` is a read-only view over one root
or an iterable of roots. `dependencies` optionally supplies a dependency lookup
for arbitrary non-future nodes for a caller-owned DAG validation.

- Iteration (`__iter__`, `iter_nodes()`, `nodes()`) yields each reachable node
  once in deterministic dependency post-order. Shared nodes appear once; a
  declared cycle raises `CycleError`.
- `dependency_graph()` maps each node to its declared future dependencies.
- `validate()` returns the view after checking for declared cycles.
- `shape()` returns a `GraphShape`; `render()` returns deterministic ASCII;
  `to_dict()` returns JSON-friendly data. These honor `dependencies=` for
  arbitrary nodes, matching iteration and validation.
- `failure_origin(node)` returns the `FailureOrigin(step, error)` behind a
  failed or cancelled step, or `None`: a failed step reports itself, and a
  cancelled step reports the failed step that cancelled it. Origins survive only
  while that step's recorded outcome is current; clearing/invalidating/new
  execution removes it. Direct cancellation has no dependency origin.

Module helpers: `iter_postorder(nodes, deps_of, *, visiting=None)`,
`dependency_graph(roots)`, `validate(roots, dependencies=None)`,
`snapshot(roots, dependencies=None)` (alias of
`GraphShape.snapshot(roots, dependencies=None)`). `GraphShape` exposes `roots`,
`nodes`, `edges`, `dependents`, `render()`, and `to_dict()`.
`Edge(source, target, kind)` stores the scheduler
direction: `source` depends on or returns `target`; `kind` is `"declared"` or
`"returned"`. Returned edges are recorded after a body returns a future and are
included in later snapshots; snapshots are not live and never execute anything.

## `RecursivePool` — bounded evaluation

`RecursivePool(max_workers=16)` lazily creates a bounded thread executor and
works as a context manager (`__enter__` rejects re-entry; `close()` is terminal
and idempotent). Process-mode steps still run each attempt in a child process
from a pool worker.

- `submit(step, *, force=False) -> Evaluation` starts a graph evaluation and
  returns a non-blocking handle. `result(step, timeout=None, *, force=False)`
  submits and waits for the final resolved value.
- Each `Evaluation` owns its entries, claims, resolution/returned-work expansion,
  cancellation, and result: `result(timeout=None)`, `exception(timeout=None)`,
  `done()`, `cancelled()`, `add_done_callback(fn)`, and `cancel()`. Returned
  work is resolved recursively for the root and dependency inputs; returned-work
  cycles raise `CycleError` during evaluation.
- Reuse: unchanged steps reuse their current outcomes; changing/clearing inputs
  or overriding/resetting policy invalidates affected work, including transitive
  dependents across declared and returned edges; only changed steps and
  dependents rerun. `force=True`
  reruns every reachable step once per evaluation without changing inputs,
  limits, observers, or relationships; while the root is owned by another
  evaluation, the forced evaluation is deferred and applies on the next
  evaluation without affecting the current run.
- Failure: the failed step's exception reaches its requesters unchanged;
  dependents are cancelled transitively and never run; independent branches
  continue. Dependents record the failed step origin (see `failure_origin`).
- Cancellation: `Evaluation.cancel()` cancels exactly that evaluation's pending
  and active entries, including returned step work, through each entry's own raw
  outcome, generation, and execution. Active Python is logically cancelled
  without joining; retries stop and late settlement is discarded, while settled
  outcomes are kept. Engine-spawned process children are terminated and reaped
  before cancellation returns. Overlapping direct runs, plain caller futures,
  and other evaluations are not cancelled. A cancelled active step's claim stays
  held until its attempt loop and any timed-out daemon bodies physically exit,
  so a fresh evaluation cannot overlap abandoned work. `pool.close()` performs
  this cancellation and then shuts down the executor with waiting.
- Concurrent evaluations and busy steps: pool evaluations claim steps as they
  reach them. If another pool evaluation already owns a step, the later whole
  evaluation is rejected with `BusyStepError` at that point: its pending work is
  cancelled, running work finishes, and already-settled results are kept. A
  `force=True` evaluation whose root is busy instead waits for the root to be
  released and runs next, leaving the current run unaffected. Direct
  `RecursiveFuture.run()` does not claim steps and may overlap.
- Plain `concurrent.futures.Future` dependencies are awaited/resolved as external
  work (value-only, not graph nodes); their failure cancels dependents.
- `BusyStepError`, `CycleError`, `UnavailableInputError` are public errors;
  `AttemptPolicy` is validated before work. Step and evaluation cancellation use
  the same execution rule with different blast radius; busy rejection and task
  failure are not operator cancellation.
