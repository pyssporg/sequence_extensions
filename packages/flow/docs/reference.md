# flow — reference

`sequence-extensions-engine` is the audit-first mini flow engine. Its public
surface is seven names: `@node`, `gather`, `FlowGraph`, `FlowNode`,
`FlowExecutor`, `Run`, and `RunLog`. Runnable tours:
[`campaign.py`](/packages/flow/examples/campaign.py),
[`policies.py`](/packages/flow/examples/policies.py),
[`run_log.py`](/packages/flow/examples/run_log.py),
[`process_pool.py`](/packages/flow/examples/process_pool.py), and the plan
workflow [`plan_workflow.py`](/packages/flow/examples/plan_workflow/plan_workflow.py).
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
    sims = [simulate.submit(c) for c in cases]
    evals = [evaluate.submit(s, tolerance) for s in sims]
    return gather(evals)


with FlowExecutor(max_workers=8, log="runs") as flow:
    graph = flow.construct(campaign, Path("cases"), 0.5)
    run = flow.run(graph)
```

`construct` runs the root body to build the graph; `resolve` opens declared
cheap steps for inspection; `run` executes everything, clears provisional
values, and writes a complete JSON-lines log. Futures passed as arguments are
dependency edges; `gather(value)` resolves the node handles inside a container
and preserves its shape. A node may return a value, a node handle, or a
container of handles.

## Public surface

### `@node`

```python
@node(retries=2, retry_delay_seconds=0.5, timeout=30.0, auto_resolve=False, name="simulate")
def simulate(case): ...
```

| Keyword | Default | Meaning |
| --- | --- | --- |
| `retries` | `0` | extra attempts after a failed one (`2` means up to 3). |
| `retry_delay_seconds` | `0.0` | backoff between attempts. |
| `timeout` | `None` | per-attempt wall budget; raises `TimeoutError`. |
| `auto_resolve` | `False` | open this node during `FlowExecutor.resolve`. |
| `name` | function name | node name used in identities, plans, and records. |

`@node` returns a readable callable with `.submit(...)`. A plain call runs
inline in the caller thread; `.submit(...)` creates a `FlowNode` occurrence in
the current graph. Attempt execution uses `GraphFuture(..., process=...,
timeout=..., retries=..., retry_delay=..., on_attempt=...)` directly; a
blocking `.result()` on an incomplete node inside a node body raises with
guidance instead of deadlocking.

### `FlowExecutor`

```python
FlowExecutor(*, pool=None, max_workers=16, process_workers=None,
             log="runs", summary=False, fixed_clock=False, name=None)
```

| Keyword | Default | Meaning |
| --- | --- | --- |
| `pool` | `None` | caller-owned `GraphPool`; the executor never closes it. |
| `max_workers` | `16` | worker count for the executor's default thread pool. |
| `process_workers` | `None` | choose process-backed attempts (one child per attempt) with this count; mutually exclusive with `pool=`. |
| `log` | `"runs"` | directory for `<run_id>.jsonl`; `None` or `""` disables. |
| `summary` | `False` | log container counts instead of items. |
| `fixed_clock` | `False` | byte-identical reference logs (pinned id/timing/worker/order). |
| `name` | root node name | run name prefix and `run_start.node`. |

The executor is a context manager. It owns its default pool; a caller-supplied
`pool=` is never settled by the executor. The graph is mutable state passed in;
the executor never stores it.

| Operation | Contract |
| --- | --- |
| `construct(node, *args, plan=None, **kwargs)` | Run the root body and return a `FlowGraph`. With `plan=`, load a JSON path or document, validate it against the published schema, reject unknown inputs/nodes/settings, and apply its scope and settings. |
| `resolve(graph, node=None)` | Run the `auto_resolve` frontier, or one node's prerequisite closure. Updates `value`/`provisional` in place, recomputes after fan-out, writes no run log. |
| `set_auto_resolve(graph, node)` | Mark only that node for inspection resolution. |
| `override(graph, node, *, params=None, policy=None)` | Target one node by identity (or the root with `node=None`); refuse a bare name and any read-only parameter with its reason; invalidate that node and its descendants. Policy keys are `retries`, `retry_delay_seconds`, `timeout`. |
| `reset(graph, node)` | Restore declared/base parameters and policy, invalidating the same subtree. |
| `export(graph, path=None, *, values=False)` | Return (and optionally write) a `flow-plan/3` graph document. Default omits per-node parameter values; `values=True` keeps bound values. |
| `run(graph, *, cancel=None)` | Execute everything, ignore `auto_resolve`, clear provisional values, write a complete log. `cancel` is a caller-owned `threading.Event`; a requested cancel returns a `Run` with `status="cancelled"` without raising. |

Policy precedence is explicit code override (`override(policy=...)`), then
plan policy, then an `@node` keyword, then the built-in default. A parameter
supplied explicitly by code is read-only; a parameter forwarded from another
node's parameter remains settable.

### `FlowGraph` and `FlowNode`

`FlowGraph` public members: `nodes`, `find(name, *, path=None, instance=None)`,
`records`, `blocked`, `partial`. `nodes` lists the root and every discovered
node occurrence. `find` selects by name and optional path/instance identity.
`records` is the complete in-memory log of the last run. `blocked` pairs
stopped nodes with their unresolved dependencies; `partial` is true while any
node lacks a value.

`FlowNode` public members: `name`, `path`, `instance`, `params`, `policy`,
`auto_resolve`, `value`, `provisional`, `children`. `children` returns direct
dependents whose arguments hold this node's value. `params` and `policy` expose
current effective values.

### `gather`

`gather(value)` returns a node handle for `value` with its futures replaced by
results. Containers keep their shape at any depth (`list`, `tuple`, namedtuple,
`set`, `frozenset`; any `Mapping` becomes a plain `dict`); dict keys are kept.
A bare future resolves to a one-element list, any other iterable to a list.
`gather` requires an active graph.

### `Run`

`Run` fields: `result`, `run_id`, `node`, `status` (`ok` / `error` /
`cancelled`), `log`, `duration_ms`, `attempt`, `started`, `ended`, `error`,
`failed_nodes`. A failed run raises the node's exception with `.run` attached;
`failed_nodes` lists non-root error/skipped paths, including fire-and-forget
failures.

## Plans — `flow-plan/3`

`flow.export(graph)` returns the graph document: schema marker, root input
values, per-node entries (id, name, kind `node`/`gather`, path, instance,
`auto_resolve`, policy, parameters), and edges. It carries no executor
setting. Parameter entries carry `name`, `type`, `required`, `default`, and
optional `value`, `read_only`, and `reason`; a dependency-supplied parameter is
read-only (`supplied by another step`). The inspection plan omits per-node
`value` fields; `values=True` keeps them. Root input values remain part of the
document so an inspection plan can be loaded and run later.

```python
with FlowExecutor(log="runs") as flow:
    graph = flow.construct(campaign, Path("cases"), 0.5)
    copy = flow.construct(campaign, plan=flow.export(graph))
    run = flow.run(copy)
```

The published schema is
`packages/flow/src/sequence_extensions/schemas/flow-plan-3.schema.json`
(draft 2020-12). The engine validates loaded documents strictly against the
same shape and rejects unknown inputs, nodes, parameters, or settings before
execution. Plans are plain JSON; plan comparison is external (no engine
comparison member ships).

## The run log — the executed truth

One JSON-lines file per run (schema 3). Record kinds:

- `run_start` — `run_id`, `node`, `attempt`, `started`, `version`, args/kwargs.
- `node` — one record per attempt: `node`, `path`, `instance`, `attempt`,
  `parent_attempt`, `status` (`ok` / `error` / `timeout` / `cancelled` /
  `skipped`), `dependencies` (upstream identities ordered by `(path,
  instance)`), inputs, timing, `worker`, `policy` (`retries`,
  `retry_delay_seconds`, `timeout`, and per-field `source`: `code`, `plan`,
  `node`, or `builtin`), and result/error. A `skipped` record has `attempt` 0
  and a `reason` (`dependency failed`, `cancelled`, `cancelled (run failed)`,
  `dispatch failed`, `pending at run end`) and carries no policy.
- `run_end` — `status` (`ok` / `error` / `cancelled`), result or error, and
  `failed_nodes` when non-empty.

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
`node.submit()` and returning a live future inside a process worker are
rejected. Scripts using process mode need an `if __name__ == "__main__":`
guard.
