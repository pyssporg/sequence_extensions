# flow — reference

`sequence-extensions-engine` is the audit-first mini flow engine. Its public
surface is six names: `@node`, `gather`, `FlowGraph`, `FlowExecutor`, `Run`, and
`RunLog`; `FlowNode` is private occurrence metadata. Runnable tours: the shared CLI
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

A node call returns a fresh lazy `RecursiveFuture` handle and never runs the
body or returns a value; outside a graph it is a detached root, and inside an
active graph it registers one occurrence. `FlowExecutor.lazy_root(node, *args, plan=None, **kwargs)` returns a detached lazy root handle and, with `plan=`, takes no extra arguments and binds root inputs from the plan. `FlowExecutor.construct(handle, plan=None, expand=False)` accepts only a detached lazy handle. Without a plan, its default is root-only; `expand=True` composes the root only when the root's effective `auto_resolve` is true. A `flow-plan/4` plan instead reproduces saved overrides and exploration for unvalidated display without calling a node body; `expand=True` then synchronizes current code and resolves the effective `auto_resolve` frontier. Restore with the default `expand=False` when caller edits must precede that synchronization. Non-v4 markers fail before composition. Raw direct expansion passes pending handles unchanged, propagates any `BaseException` unchanged, and records only a direct returned occurrence in construction-only `_construct_return_refs`; graph invalidation clears that snapshot, and runtime returned edges remain futures-owned. Each `construct` validates the declared graph with the public `validate` helper, raising `CycleError` on a declared cycle before the declared nodes are evaluated; `resolve` and `run` also validate the graph at entry.
`resolve` expands and materializes lazy children by evaluating occurrence
futures directly with `RecursiveFuture.run()` after resolving their argument
dependencies, falling back to one `RecursivePool.submit(future)` evaluation when
a dependency's raw result is a returned future so futures resolves that
dependency's returned work; the target's own returned work stays pending.
`resolve` returns a provisional snapshot mapping resolved `FlowNode` occurrences
to values derived from graph futures outcomes (no run log, no values stored on
nodes, no resolve-result envelope); an explicit target's snapshot includes every
node with a complete value, while the `auto_resolve` frontier omits nodes with
pending returned work. `run` evaluates lazily
as bodies register child handles, clears each occurrence's persistent-future
state, and writes a complete JSON-lines log. Node handles passed as arguments are real futures and
declared dependency edges; `gather(value)` returns a lazy handle that resolves
the handles inside a container and preserves its shape. A node body returns its
raw result; returned futures must be direct or explicitly wrapped in
`gather(...)` or futures `unpack(iterable)`, while bare containers are opaque to
futures and their contents are not followed. Returned futures resolve recursively
as returned work, so `Run.result` is the actual final value. Occurrence metadata is
reached through `graph.nodes`, `graph.find(...)` (name, future handle, or `FlowNode`), or
executor lookup (future handle or `FlowNode`).

Each occurrence owns one persistent `RecursiveFuture` created at occurrence
creation with the real call arguments (the thread wrapper preserves the original
signature; process mode uses picklable `ProcessBody` exposing the original
signature). `resolve` and `run` reuse that future: policy override/reset uses
futures `override_policy`/`reset_policy`, input mutation uses futures
`override`/`reset_input`/`override_arguments`/`reset_arguments`, and no flow
future is rebuilt; overrides invalidate through futures, while graph
rebuild/prune metadata remains for dynamic descendants and clears construction-only
returned snapshots. `resolve` evaluates each
needed occurrence future directly with `RecursiveFuture.run()` after its
argument dependencies resolve, falling back to one `RecursivePool.submit(future)`
evaluation when a dependency's raw result is a returned future so futures
resolves that dependency's returned work; the target's own returned work stays
pending. `run` submits the root future once to `RecursivePool`.
Every node that executes is reachable through returned work, argument dependencies, or
`gather`, and a dropped handle is an unexecuted occurrence. `on_attempt` hooks
assemble records. `GraphNodes` is the single transient flow audit projection over
futures-owned outcomes, failure origins, and `returned_dependency`; bare containers
stay opaque, and flow stores no outcomes or runtime returned edges. `Finalize` consumes
that projection for records, verdict, and process replay rather than repeating
dependency-cause walks. Ordinary runtime graph reads use `GraphShape`; finalization
uses an identity-seen public-state fallback only for an already-recorded cycle. The
cancellation watcher accepts a pre-submit stop or delegates one active run to its
owned futures `Evaluation.cancel()`; flow never cancels occurrence futures. Accepted
cancellation is sticky, while a stop event after evaluation completion cannot rewrite
the verdict. Futures enforces a node's timeout over that node's own function
body (its attempt, thread or process child) and gives each retry a fresh limit;
expiry reports the attempt as `timeout` (`TimeoutError`), abandons the attempt,
and kills a timed-out process child. A parent's timeout does not bound returned
work or a child sub-workflow: a returned child needs its own timeout, its record
is `timeout`, and the parent fails as `error` with the propagated `TimeoutError`.
There is no subtree timeout. Run cancellation delegates the whole owned evaluation,
including its returned work. A returned pending plain
`concurrent.futures.Future` is awaited without a timeout of its own; flow arms no
returned-work timer. `Pass` is an observer/runtime, not a per-node scheduler.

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
| `timeout` | `None` | per-attempt wall budget for the node's own function body (thread or process child); each retry gets a fresh limit, expiry reports `timeout` (`TimeoutError`), and a timed-out process child is killed. Does not bound returned work or child sub-workflows. |
| `save_payloads` | `False` | write each executed attempt's projected args/kwargs and result or error to a JSON sidecar beside the log and record its path and sha256. |
| `auto_resolve` | `False` | open this node during `FlowExecutor.resolve`. |
| `name` | function name | node name used in identities, plans, and records. |

An omitted `retries`, `retry_delay_seconds`, `timeout`, or `save_payloads` stays
unset on the node and resolves to the effective default with policy source
`builtin`; an explicit keyword is recorded with source `node`. `@node` returns a
`NodeFunction` whose call returns a fresh lazy `RecursiveFuture` handle and never
runs the body or returns a value: outside a graph the handle is a detached root,
and inside an active graph it registers and returns one occurrence; node calls
inside a process worker are rejected. The occurrence owns one
persistent
`RecursiveFuture(..., process=..., timeout=..., retries=..., retry_delay=...,
on_attempt=..., guard=...)` created with the real call arguments; the thread
wrapper preserves the original signature, and process mode uses the picklable
`ProcessBody` exposing it. `NodeFuture.sync` keeps the future aligned with the
occurrence's arguments and policy through futures `override`,
`override_arguments`, and `override_policy`; `process=True` dispatches through
the child-process attempt engine. Graph evaluation (`run`/`resolve`) lets
futures resolve the graph; `run` and `Finalize` read each occurrence's outcome
through `GraphNodes.outcome`, projecting status, value, error, and failure origin
from futures-owned outcome state and `returned_dependency` (containers opaque)
with no completion view or result store in flow. A blocking `.result()` on an
incomplete future inside a node body raises with guidance instead of deadlocking.

### `FlowExecutor`

```python
FlowExecutor(*, pool=None, max_workers=16, process_workers=None,
             log="runs", fixed_clock=False, name=None)
```

| Keyword | Default | Meaning |
| --- | --- | --- |
| `pool` | `None` | caller-owned `RecursivePool`; the executor schedules graphs through its `submit` API and never closes it. |
| `max_workers` | `16` | worker count for the executor's default thread pool. |
| `process_workers` | `None` | choose process-backed attempts (one child per attempt) with this count; mutually exclusive with `pool=`. |
| `log` | `"runs"` | directory for `<run_id>.jsonl`; `None` or `""` disables. |
| `fixed_clock` | `False` | byte-identical reference logs (pinned id/timing/worker/order). |
| `name` | root node name | run name prefix and `run_start.node`. |

The executor's public attributes mirror its keywords and stay readable on the
instance: `pool`, `max_workers`, `process_workers`, `log`, `fixed_clock`, and
`name`.

The executor is a context manager. It owns its default pool; a caller-supplied
`pool=` is never settled by the executor. Graph evaluation goes through the
pool's `submit` API: flow submits the root occurrence's persistent future once.
Futures owns graph scheduling, dependency and runtime returned-work resolution,
outcomes and failure origins, graph shape, raw arguments, attempt rules/defaults
and execution, per-attempt timeout enforcement, policy override, exact
step/evaluation cancellation, and downstream invalidation. Flow keeps occurrence
identity, the construction-only returned occurrence map, resolved invocation
propagation, sparse policy layers and provenance, plan, audit, log, in-body parent
identity, returned-work aggregate duration, process records, and run-scoped
cancellation acceptance and verdict. Every executed node is reachable through
returned work, argument dependencies, or `gather`; a dropped handle is an
unexecuted occurrence. `Pass` is an observer/runtime over the futures graph with
no eager threads and no detached drain. The cancellation watcher accepts one
pre-submit or active-run stop and calls only its owned evaluation's
`Evaluation.cancel()`; completion and accepted cancellation have one winner.
`Finalize`, `AttemptRecords`, and `AttemptExecution` adapt records and process
replay. The graph is mutable state passed in; the executor never stores it.

| Operation | Contract |
| --- | --- |
| `lazy_root(node, *args, plan=None, **kwargs)` | Return a detached lazy `RecursiveFuture` root handle for a `@node` function; with `plan=`, accept no `args`/`kwargs` and bind root inputs from the plan document. |
| `construct(handle, plan=None, expand=False)` | Accept only a detached lazy root handle and validate the declared graph, raising `CycleError` on a cycle. Fresh construction defaults to root-only; `expand=True` composes the root only when its effective `auto_resolve` is true. A v4 plan restores saved exploration for unvalidated display with zero node-body calls; `expand=True` synchronizes current code and resolves effective `auto_resolve`. Non-v4 markers fail before any body. |
| `resolve(graph, node=None)` | Synchronize restored documents from current code before evaluating the `auto_resolve` frontier or one target; saved composers are re-evaluated only when required. Validate the graph, then evaluate (a future handle, `FlowNode`, or root `None`): each needed occurrence future is evaluated lazily with direct `RecursiveFuture.run()` after its argument dependencies resolve, falling back to one `RecursivePool.submit(future)` evaluation when a dependency's raw result is a returned future so futures resolves that dependency's returned work; the target's own returned work stays pending. Return a provisional snapshot dict mapping resolved `FlowNode` occurrences to values derived from graph futures outcomes (`GraphNodes.resolved_value`); explicit target snapshots include all complete nodes, frontier snapshots omit nodes with pending returned work. Write no run log and store nothing on nodes. |
| `enable_auto_resolve(graph, node)` | Mark one node (future handle, `FlowNode`, or root `None`) for inspection resolution. |
| `override(graph, node, *, params=None, policy=None, auto_resolve=None)` | Target one exact occurrence by future handle, `FlowNode`, or root `None`; bare names and `@node` functions must go through `graph.find(...)`. On a fresh graph, refuse read-only parameters and synchronize/invalidate through futures. On a restored document, record authoritative root-input or exact-identity parameter, partial-policy, and `auto_resolve` intent without trusting cached editability. Current code decides code-wins when Resolve, expansion, or Execute synchronizes the document. Policy keys are `retries`, `retry_delay_seconds`, `timeout`, `save_payloads`. |
| `reset_overrides(graph, node)` | On a fresh graph, restore declared/base parameters and policy through futures synchronization. On a restored document, remove that exact override; resetting the root also restores the original saved root inputs. The next operational synchronization uses current code. |
| `export_plan(graph, path=None)` | Return and optionally write the deterministic current `flow-plan/4` override-and-exploration document. Root inputs and explicit overrides are authoritative; cached nodes and edges are display data. No provisional outcomes are included. |
| `run(graph, *, cancel=None)` | Validate the graph, evaluate lazily as bodies register child handles, execute all reachable work (returned work, argument dependencies, and `gather`; a dropped handle is an unexecuted occurrence), ignore `auto_resolve`, clear each occurrence's persistent-future state, write a complete log. A restored override-and-exploration document first synchronizes from current code, then recomposes everything fresh: cached display data and provisional values are never execution authority. Stale identities and unconsumed Execute overrides fail; failures may carry the actual partial view as `exc.plan`. `Run.result` is the root's actual final value after returned work resolves; a resolved `None` is success, while rootless completion without accepted cancellation is an error. `cancel` is a caller-owned `threading.Event`: a pre-submit stop is accepted directly, and an active stop delegates to the owned `Evaluation.cancel()`. Accepted cancellation returns `status="cancelled"` without raising; a later stop never rewrites completion. One graph admits one active `run` through finalization; an overlapping call raises `RuntimeError` promptly instead of queuing or deadlocking reentrant execution. Separate graphs remain concurrent, and sequential rerun is allowed after finalization. After a cancelled run returns, futures claims still reject same-graph rerun until abandoned Python exits. |

Policy precedence is explicit code override (`override(policy=...)`), then
plan policy, then an `@node` keyword, then the built-in default, applied field
by field; the log labels the sources `code`, `plan`, `node`, and `builtin`.
Document overrides carry intent; cached effective policy never establishes that precedence.
Policy fields are `retries` (`0`), `retry_delay_seconds` (`0.0`), `timeout`
(`None`), and `save_payloads` (`False`). Futures `AttemptPolicy` owns attempt
defaults and runtime validation; flow retains sparse policy layers, provenance,
the plan/schema mapping, and `save_payloads`. Policy overrides sync the occurrence's
persistent future through futures `override_policy`/`reset_policy`. Parameter
specs and resolved invocation propagation use `RecursiveFuture.describe_call`,
plan signature descriptors use `describe_parameters`, and fallback raw call slots
use public `arguments`; flow stores no parameter layout or raw-call cache. A
parameter supplied explicitly by code is read-only; a parameter forwarded from
another node's parameter remains settable.

### `FlowGraph` and occurrence metadata

`FlowGraph` public members: `nodes`, `find(name, *, path=None, instance=None)`,
`records`, `blocked_frontier`, `has_unresolved_nodes`. `nodes` lists the root and
every discovered occurrence metadata record. `find` selects by node name or
future handle and optional path/instance identity. `records` is the complete
in-memory log of the last run. `blocked_frontier` pairs nodes without a complete
futures-derived value with their unresolved argument dependencies;
`has_unresolved_nodes` is true while any node lacks a complete value from its
futures outcome.

Each `nodes` entry is private occurrence metadata (the unexported `FlowNode` in
`_internal/graph.py`, mapped from its future handle by
`_internal/occurrences.py`): `name`, `path`, `instance`, `params`, `policy`,
`auto_resolve`, `dependents`. Metadata carries no value, provisional flag, or
error; resolution state is derived from each node's futures outcome through
`GraphNodes.resolved_value`, and `resolve` returns the provisional snapshot
dict. `dependents` maps `GraphShape` declared and recorded returned edges into
occurrence order and adds only pending direct returns discovered by raw
construction; graph invalidation clears that construction snapshot. `params` and
`policy` expose current effective values. `auto_resolve` is a writable boolean
property.

### `gather`

`gather(value)` returns a lazy `RecursiveFuture` handle for the gather occurrence
with its futures replaced by results. Containers keep their shape at any depth
(`list`, `tuple`, namedtuple, `set`, `frozenset`; any `Mapping` becomes a plain
`dict`); dict keys are kept. A bare future resolves to a one-element list, any
other iterable to a list. The gather occurrence carries its template and
dependency metadata and runs through the same persistent `RecursiveFuture` as
other nodes (`AttemptExecution.collect_unwrapped`, `process=False`); plans show
`kind: "gather"` with empty `params`, and run logs omit gather records. `gather`
requires an active graph. For containers of node handles in flow, use
`gather(...)`; returned futures must be direct or explicitly wrapped with
`gather(...)` or futures `unpack(iterable)`; bare containers are opaque to
futures and their contents are not followed.

### `Run`

`Run` is frozen with fields `result`, `run_id`, `node`, `status` (`ok` /
`error` / `cancelled` from `run()`), `log`, `duration_ms`, `attempt`, `started`,
`ended`, `error`, `failed_nodes`. `result` is the root's actual final value after
returned handles and futures resolve as returned work (`None` on error or
cancellation). A failed run raises the node's exception with `.run` attached;
`failed_nodes` lists non-root error/skipped paths among reachable work.

## Plans — `flow-plan/4`

`flow.export_plan(graph)` returns the current override-and-exploration document. It is not executable effective runtime state. Its authority and display roles are:

| Field | Role |
| --- | --- |
| `root` and `parameters` | Authoritative selected root identity and root input values. Root policy and `auto_resolve` are cached display metadata. |
| `overrides` | Authoritative explicit parameter, partial-policy, and `auto_resolve` intent keyed by exact `(name, path, instance)` identity. |
| `returned` | Authoritative explored composers and their known returned occurrences. |
| `nodes` and `edges` | Cached occurrence and relationship display data, including effective values, `read_only`, and `reason`; never code-wins authority. |

The document contains no provisional results, outcomes, executor settings, or run metadata. Strict display restore reproduces saved inputs, overrides, and exploration with zero node-body calls and remains unvalidated. Export before synchronization returns the same saved document, including forged cached display values:

```python
with FlowExecutor(log="runs") as flow:
    graph = flow.construct(flow.lazy_root(campaign, Path("cases"), 0.5))
    saved = flow.export_plan(graph)
    restored = flow.construct(flow.lazy_root(campaign, plan=saved), plan=saved)
    assert flow.export_plan(restored) == saved  # unvalidated display only

    flow.override(restored, None, auto_resolve=True)
    flow.resolve(restored)  # synchronize current code before permitted expansion
    synchronized_view = flow.export_plan(restored)
    run = flow.run(restored)  # synchronize, recompose fresh, write a complete log
```

Before Resolve, Execute, or permitted automatic expansion, code synchronization recomposes necessary composition and applies explicit overrides with code-wins. Cached nodes, edges, effective values, `read_only`, `reason`, and value equality never decide what may execute. Changed saved identities produce stale-identity diagnostics, and unconsumed Execute overrides fail. Manual Resolve executes only required prerequisite work without a log; Execute recomposes everything fresh with complete logs. Post-operation exports are synchronized views with no outcomes.

V4's [tagged value codec](breakdown/02-architecture/flow-plan-4-is-the-wire-contract.md) keeps integers with magnitude at most `9007199254740991` as JSON numbers and encodes larger integers as `$flow: "int"` decimal strings. Every Python float uses `$flow: "float"` with `repr(value)`, preserving finite form (`1.0`), negative zero (`-0.0`), and non-finite values. Other supported values are `None`, strings, booleans, `Path`, bytes, bytearrays, lists, tuples, dictionaries, sets, and frozensets. Custom objects, cyclic containers, malformed tags, unsupported values, and required parameters set to `None` fail explicitly. Portable signatures cannot be variadic. Returned work must be one direct flow occurrence, and gather templates must be flat lists of occurrences.

Every non-v4 marker raises an unsupported-schema error before any node body. The only published schema is `packages/flow/src/sequence_extensions/schemas/flow-plan-4.schema.json` (draft 2020-12). Runtime checks add identity, relationship, value-codec, and current-code synchronization rules. Plans are plain JSON; comparison is external.

## The run log — the executed truth

One JSON-lines file per run (schema 4). Record kinds:

- `run_start` — `run_id`, `node`, `attempt`, `started`, `version`, args/kwargs.
- `node` — one record per attempt. `(node, path, instance)` is exact occurrence identity, independent of arguments and arrival order; `attempt` distinguishes retries. Records carry `parent_attempt`, `status` (`ok` / `error` / `timeout` / `cancelled` /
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

Attempt ordinals come from futures callbacks, including pending settlement.
`parent_attempt` remains flow occurrence identity, and pending returned-work
`duration_ms` covers the aggregate body-plus-returned-work interval rather than
only the callback's body duration.

With policy `save_payloads` true, each executed node attempt writes a JSON
sidecar file under `<run_id>.payloads/` beside the run log. The sidecar holds
that attempt's JSON-projected args/kwargs and result or error, using the same
projection as the log rather than exact Python objects; the node record's
`payload.path` is relative to the log directory and `payload.sha256` is the
sidecar's hex digest.

Writing (`RunLog(path, *, fixed_clock=False)` exposes `path` and `fixed_clock`):

- `RunLog.open()` — create the parent directory and open the file. A fixed-clock
  path is exclusive across threads and POSIX processes and fails if another run
  holds it.
- `RunLog.write(record)` — append one record as a JSON line (thread-safe,
  flushed); `seq` and `schema` are added on write. Reference mode buffers the
  record until `close()`. Writing to a closed or never-opened log raises.
- `RunLog.abandon()` — drop every later record; writes after it are no-ops.
  The flow writes its records before abandoning and closing; this is a
  defensive guard against late attempt/thread records after finalization (a
  per-node timeout can leave an abandoned thread running).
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
the run log, and identity. Thread-mode node wrappers preserve the original
function signature; process mode uses the picklable `ProcessBody` that exposes
it. Node aliases are per module so module-level nodes pickle. A timed-out child
is killed and the parent writes the `timeout` record; attempt records a child
returns replay before `run_end`. The root body runs on the driver, so
process-mode fan-out is built in the parent process; node calls and returning a
live future inside a process worker are rejected. Accepted run cancellation terminates
and reaps engine-started process children before returning; it does not join abandoned
Python threads. Late records are excluded, so the complete run log is stable at return.
Scripts using process mode need an `if __name__ == "__main__":` guard.
