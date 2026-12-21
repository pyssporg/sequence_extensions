# flow — reference

`sequence-extensions-engine` is the audit-first mini flow engine. Its public
surface is seven names: `@node`, `gather`, `FlowGraph`, `FlowNode`,
`FlowExecutor`, `Run`, and `RunLog`. Runnable tours: the shared CLI
[`cli.py`](/packages/flow/examples/cli.py) over small modules
[`overview.py`](/packages/flow/examples/overview.py),
[`inspection.py`](/packages/flow/examples/inspection.py),
[`planning.py`](/packages/flow/examples/planning.py),
[`graph_members.py`](/packages/flow/examples/graph_members.py),
[`gather_shapes.py`](/packages/flow/examples/gather_shapes.py),
[`policies.py`](/packages/flow/examples/policies.py),
[`run_log.py`](/packages/flow/examples/run_log.py),
[`process_nodes.py`](/packages/flow/examples/process_nodes.py),
[`shared_pool.py`](/packages/flow/examples/shared_pool.py),
[`cancel.py`](/packages/flow/examples/cancel.py), and
[`campaign.py`](/packages/flow/examples/campaign.py); see
[`examples/README.md`](/packages/flow/examples/README.md) for the ordered tour.
The engine design is owned by the
[flow breakdown](/packages/flow/docs/breakdown/README.md).

## Usage

```python
from pathlib import Path

from sequence_extensions.flow import FlowExecutor, gather, node


@node(retries=2, retry_delay_seconds=0.1, timeout=60.0)
def simulate(case: Path) -> dict: ...


@node
def evaluate(sim: dict, tolerance: float) -> dict: ...


@node
def campaign(cases_dir: Path, tolerance: float = 0.5) -> list:
    cases = sorted(cases_dir.glob("*.csv"))
    sims = [simulate(c) for c in cases]
    evals = [evaluate(s, tolerance) for s in sims]
    return gather(evals)


with FlowExecutor(max_workers=8, log="runs") as flow:
    graph = flow.construct(campaign(Path("cases"), 0.5))
    run = flow.run(graph)
```

A node call returns a fresh lazy `FlowNode` handle and never runs the body or
returns a value; outside a graph it is a detached root, and inside an active
graph it registers one occurrence. `construct(handle)` with a lazy root yields a
root-only graph when the root's `auto_resolve` is `False` and expands the root
body when it is `True`; `construct(campaign, args...)` over a bare `@node`
function remains the compatibility path and expands the root body eagerly. Each
`construct` validates the declared graph with the public `validate` helper,
raising `CycleError` on a declared cycle before the declared nodes are evaluated;
`resolve` and `run` also validate the graph at entry. `resolve` expands and materializes lazy children and
settles returned handles one level at a time, or resolves the `auto_resolve`
frontier; `run` evaluates lazily as bodies register child handles, clears
provisional values, and writes a complete JSON-lines log. Node handles passed as
arguments are dependency edges; `gather(value)` resolves the node handles inside
a container and preserves its shape. A node may return a value, a node handle,
a `RecursiveFuture` or plain `Future`, or a container of handles. Each `FlowNode`
occurrence owns one persistent `RecursiveFuture`, built at construction and
reused by `resolve` and `run` passes; it is rebuilt only when its kind, function,
process flag, or effective policy changes, and its state is cleared when the node
is invalidated or a run starts. During `run` and `resolve`, flow submits each
node's persistent future through `RecursivePool.submit` and tracks it through a
flow-private completion bridge that mirrors the pool's public `Evaluation` via
`add_done_callback`: returned handles and futures resolve recursively to the final
value, so `Run.result` is the actual final value.

## Public surface

### `@node`

```python
@node(retries=2, retry_delay_seconds=0.5, timeout=30.0, save_payloads=False, auto_resolve=False, name="simulate")
def simulate(case): ...
```

The decorator accepts `@node` or `@node(...)`; its keywords are `retries`,
`retry_delay_seconds`, `timeout`, `save_payloads=False`, `auto_resolve=False`, and `name=None`.

| Keyword | Effective default | Meaning |
| --- | --- | --- |
| `retries` | `0` | extra attempts after a failed one (`2` means up to 3). |
| `retry_delay_seconds` | `0.0` | backoff between attempts. |
| `timeout` | `None` | per-attempt wall budget; raises `TimeoutError`. |
| `save_payloads` | `False` | write each executed attempt's projected args/kwargs and result or error to a JSON sidecar beside the log and record its path and sha256. |
| `auto_resolve` | `False` | open this node during `FlowExecutor.resolve`. |
| `name` | function name | node name used in identities, plans, and records. |

An omitted `retries`, `retry_delay_seconds`, `timeout`, or `save_payloads` stays
unset on the node and resolves to the effective default with policy source
`builtin`; an explicit keyword is recorded with source `node`. `@node` returns a
`NodeFunction` whose call returns a fresh lazy `FlowNode` handle and never runs
the body or returns a value: outside a graph the handle is a detached root, and
inside an active graph it registers and returns one occurrence. `.submit(...)` is
a compatibility alias that requires an active graph; bare calls inside a process
worker are rejected. Each node occurrence owns one persistent
`RecursiveFuture(..., process=..., timeout=..., retries=..., retry_delay=...,
on_attempt=..., guard=...)`, reused across
`run`/`resolve` passes and rebuilt only when its function, process flag, or
effective policy changes; `process=True` dispatches through the child-process
attempt engine. Graph evaluation (`run`/`resolve`) submits each node's persistent
`RecursiveFuture` to `RecursivePool.submit` and
observes the returned public `Evaluation` through a flow-private completion bridge
(mirrored with `add_done_callback`) for values, errors, cancellation, and
`Run.result`; returned work resolves there. Returned-work timeout watches the
node's bridge completion and cancels the returned
future and completion on expiry, and a returned future's failure cause comes from
public `RecursiveFuture.failure_origin`. A blocking `.result()` on an incomplete node inside a
node body raises with guidance instead of deadlocking.

### `FlowExecutor`

```python
FlowExecutor(*, pool=None, max_workers=16, process_workers=None,
             log="runs", summary=False, fixed_clock=False, name=None)
```

| Keyword | Default | Meaning |
| --- | --- | --- |
| `pool` | `None` | caller-owned `RecursivePool`; the executor schedules graphs through its `submit` API and never closes it. |
| `max_workers` | `16` | worker count for the executor's default thread pool. |
| `process_workers` | `None` | choose process-backed attempts (one child per attempt) with this count; mutually exclusive with `pool=`. |
| `log` | `"runs"` | directory for `<run_id>.jsonl`; `None` or `""` disables. |
| `summary` | `False` | log container counts instead of items. |
| `fixed_clock` | `False` | byte-identical reference logs (pinned id/timing/worker/order). |
| `name` | root node name | run name prefix and `run_start.node`. |

The executor's public attributes mirror its keywords and stay readable on the
instance: `pool`, `max_workers`, `process_workers`, `log`, `summary`,
`fixed_clock`, and `name`.

The executor is a context manager. It owns its default pool; a caller-supplied
`pool=` is never settled by the executor. Graph evaluation goes through the
pool's `submit` API: flow submits each node's persistent `RecursiveFuture` and
registers a flow-private completion bridge over the returned public `Evaluation`
for values, errors, cancellation, and `failure_origin` cause resolution, so
returned handles and futures resolve to the final value. Nodes are
not claimed or bound, so a caller-owned pool can serve several runs and pools may
submit the same graph without ownership errors. The graph is mutable state passed
in; the executor never stores it.

| Operation | Contract |
| --- | --- |
| `construct(node, *args, plan=None, **kwargs)` | Return a `FlowGraph` and validate its declared graph via the public `validate` helper, raising `CycleError` on a cycle. A lazy `FlowNode` root yields a root-only graph when `auto_resolve=False` and expands the root body when `auto_resolve=True`; a bare `@node` function with arguments remains the compatibility path that runs the root body eagerly. With `plan=`, load a JSON path or document, validate it against the published schema, reject unknown inputs/nodes/settings, and apply its scope and settings. |
| `resolve(graph, node=None)` | Validate the graph, then run the `auto_resolve` frontier or resolve one node: expanding/materializing lazy children and settling returned handles one level at a time, recursively resolving unvalued or stale argument dependencies before the target. Updates `value`/`provisional` in place, recomputes after fan-out, writes no run log. |
| `enable_auto_resolve(graph, node)` | Mark only that node for inspection resolution. |
| `override(graph, node, *, params=None, policy=None, auto_resolve=None)` | Target one node by identity (or the root with `node=None`); refuse a bare name and any read-only parameter with its reason; validate `auto_resolve` as a boolean (`auto_resolve must be true or false`) and set that occurrence's flag; invalidate that node and its descendants when parameters or policy change. Policy keys are `retries`, `retry_delay_seconds`, `timeout`, `save_payloads`. |
| `reset_overrides(graph, node)` | Restore declared/base parameters and policy, invalidating the same subtree. |
| `export_plan(graph, path=None, *, values=False)` | Return (and optionally write) a `flow-plan/3` graph document. Default omits per-node parameter values; `values=True` keeps bound values. |
| `run(graph, *, cancel=None)` | Validate the graph, evaluate lazily as bodies register child handles, execute everything, ignore `auto_resolve`, clear provisional values, write a complete log. `Run.result` is the root's actual final value after returned work resolves. `cancel` is a caller-owned `threading.Event`; a requested cancel returns a `Run` with `status="cancelled"` without raising. |

Policy precedence is explicit code override (`override(policy=...)`), then
plan policy, then an `@node` keyword, then the built-in default, applied field
by field; the log labels the sources `code`, `plan`, `node`, and `builtin`.
Policy fields are `retries` (`0`), `retry_delay_seconds` (`0.0`), `timeout`
(`None`), and `save_payloads` (`False`). A parameter supplied explicitly by code
is read-only; a parameter forwarded from another node's parameter remains
settable.

### `FlowGraph` and `FlowNode`

`FlowGraph` public members: `nodes`, `find(name, *, path=None, instance=None)`,
`records`, `blocked_frontier`, `has_unresolved_nodes`. `nodes` lists the root and every discovered
node occurrence. `find` selects by name and optional path/instance identity.
`records` is the complete in-memory log of the last run. `blocked_frontier` pairs
stopped nodes with their unresolved dependencies; `has_unresolved_nodes` is true while any
node lacks a value.

`FlowNode` public members: `name`, `path`, `instance`, `params`, `policy`,
`auto_resolve`, `value`, `provisional`, `result()`, `dependents`. `dependents`
returns direct dependents whose arguments or returned references depend on this
node. `params` and `policy` expose current effective values. `result()` returns
the node's bridge completion value during a run (returned work resolved to
its final value), otherwise its settled value; outside a graph with no value it
raises `RuntimeError`, and inside a node body an incomplete future raises the
guard error with guidance. `auto_resolve` is a writable boolean property.

### `gather`

`gather(value)` returns a node handle for `value` with its futures replaced by
results. Containers keep their shape at any depth (`list`, `tuple`, namedtuple,
`set`, `frozenset`; any `Mapping` becomes a plain `dict`); dict keys are kept.
A bare future resolves to a one-element list, any other iterable to a list. The
gather node carries its template and dependency metadata and runs through the
same persistent-future pass as other nodes (`AttemptExecution.collect_unwrapped`,
`process=False`); plans show `kind: "gather"` with empty `params`, and run logs
omit gather records. `gather` requires an active graph.

### `Run`

`Run` is frozen with fields `result`, `run_id`, `node`, `status` (`ok` /
`error` / `cancelled` from `run()`), `log`, `duration_ms`, `attempt`, `started`,
`ended`, `error`, `failed_nodes`. `result` is the root's actual final value after
returned handles and futures resolve through the completion bridge (`None` on error
or cancellation). A failed run raises the node's exception with `.run` attached;
`failed_nodes` lists non-root error/skipped paths, including fire-and-forget
failures.

## Plans — `flow-plan/3`

`flow.export_plan(graph)` returns the graph document: schema marker, root input
values, per-node entries (id, name, kind `node`/`gather`, path, instance,
`auto_resolve`, policy, parameters), and edges; gather entries carry empty
`params` and one edge per dependency. It carries no executor
setting. The per-node `policy` object carries the retry, pause, and time-limit
settings and the optional boolean `save_payloads` (default `false`), which
`export_plan` includes; existing required policy fields are unchanged and the
schema marker stays `flow-plan/3`. Parameter entries carry `name`, `type`, `required`, `default`, and
optional `value`, `read_only`, and `reason`; a dependency-supplied parameter is
read-only (`supplied by another step`). The inspection plan omits per-node
`value` fields; `values=True` keeps them. Root input values remain part of the
document so an inspection plan can be loaded and run later.

```python
with FlowExecutor(log="runs") as flow:
    graph = flow.construct(campaign, Path("cases"), 0.5)
    copy = flow.construct(campaign, plan=flow.export_plan(graph))
    run = flow.run(copy)
```

The published schema is
`packages/flow/src/sequence_extensions/schemas/flow-plan-3.schema.json`
(draft 2020-12). The engine validates loaded documents strictly against the
same shape and rejects unknown inputs, nodes, parameters, or settings before
execution. Plans are plain JSON; plan comparison is external (no engine
comparison member ships).

## The run log — the executed truth

One JSON-lines file per run (schema 4). Record kinds:

- `run_start` — `run_id`, `node`, `attempt`, `started`, `version`, args/kwargs.
- `node` — one record per attempt: `node`, `path`, `instance`, `attempt`,
  `parent_attempt`, `status` (`ok` / `error` / `timeout` / `cancelled` /
  `skipped`), `dependencies` (upstream identities ordered by `(path,
  instance)`), inputs, timing, `worker`, `policy` (`retries`,
  `retry_delay_seconds`, `timeout`, `save_payloads`, and per-field `source`:
  `code`, `plan`, `node`, or `builtin`), result/error, and an optional
  `payload` (`{"path": "<relative sidecar path>", "sha256": "<hex>"}`). A
  `skipped` record has `attempt` 0 and a `reason` (`dependency failed`,
  `cancelled`, `cancelled (run failed)`, `dispatch failed`, `pending at run
  end`) and carries no policy or payload.
- `run_end` — `status` (`ok` / `error` / `cancelled`), result or error, and
  `failed_nodes` when non-empty. Gather nodes produce no `node` records; their
  dependencies are attributed to the consuming node.

With policy `save_payloads` true, each executed node attempt writes a JSON
sidecar file under `<run_id>.payloads/` beside the run log. The sidecar holds
that attempt's JSON-projected args/kwargs and result or error, using the same
projection as the log rather than exact Python objects; the node record's
`payload.path` is relative to the log directory and `payload.sha256` is the
sidecar's hex digest.

Writing (`RunLog(path, *, summary=False, fixed_clock=False)` exposes `path`,
`summary`, and `fixed_clock`):

- `RunLog.open()` — create the parent directory and open the file. A fixed-clock
  path is exclusive across threads and POSIX processes and fails if another run
  holds it.
- `RunLog.write(record)` — append one record as a JSON line (thread-safe,
  flushed); `seq` and `schema` are added on write. Reference mode buffers the
  record until `close()`. Writing to a closed or never-opened log raises.
- `RunLog.abandon()` — drop every later record; writes after it are no-ops. The
  run calls it before closing so late attempt records cannot enter the log.
- `RunLog.close()` — close the file (idempotent); reference mode flushes its
  buffered records in canonical order here.

Reading:

- `RunLog.records(path)` — the whole log in file order.
- `RunLog.filter(records, record=..., node=..., status=..., attempt=..., path=...)`
  — selection; accepts a path or a record list.
- `RunLog.summarize(records)` — per-path account (`attempts`, `statuses`,
  `status`, `duration_ms`) plus the run verdict.

`RunLog` ships no comparison member; run comparison is external on the plain
JSON logs. `fixed_clock=True` buffers records and flushes at close in canonical
order with pinned timing/worker for byte-identical reference files; a fixed
path is exclusive across threads and POSIX processes.

## Process-backed attempts

`FlowExecutor(process_workers=2)` runs each submitted node attempt in a fresh
`spawn` child through the futures library; the parent owns scheduling, retry,
the run log, and identity. Node aliases are per module so module-level nodes
pickle. A timed-out child is killed and the parent writes the `timeout` record;
the child's surviving attempt record replays before `run_end`. The root body
runs on the driver, so process-mode fan-out is built in the parent process;
node calls (bare or `.submit()`) and returning a live future inside a process
worker are rejected. Scripts using process mode need an
`if __name__ == "__main__":` guard.
