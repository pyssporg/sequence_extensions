# flow — reference

`sequence-extensions-engine` is the audit-first mini flow engine: `@node` wraps a
function with retry/backoff/timeout policy, `execute_flow` opens a run, and
futures passed as arguments become dependency edges. Runnable tours:
[`packages/flow/examples/campaign.py`](/packages/flow/examples/campaign.py),
[`policies.py`](/packages/flow/examples/policies.py),
[`run_log.py`](/packages/flow/examples/run_log.py),
[`process_pool.py`](/packages/flow/examples/process_pool.py), and the plan
workflow [`plan_workflow/plan_workflow.py`](/packages/flow/examples/plan_workflow/plan_workflow.py).
The engine design is owned by the
[flow breakdown](/packages/flow/docs/breakdown/README.md).

## Usage

## flow

The mini flow engine — parallel, deterministic, audited. A **node** is a function with retry/backoff/timeout policy; `execute_flow` opens a **run**: run identity, a bounded pool, and one JSON-lines audit log. The execution model is owned by the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md).

```python
from pathlib import Path

from sequence_extensions.flow import RunOptions, execute_flow, gather, node


@node(retries=2, retry_delay_seconds=0.1, timeout=60.0)
def simulate(case: Path) -> dict: ...  # one case; flakes are retried, hangs are bounded


@node
def evaluate(sim: dict, tolerance: float) -> dict: ...


@node
def merge(evaluations: list) -> dict:
    return {
        "count": len(evaluations),
        "mean_score": sum(e["score"] for e in evaluations) / len(evaluations),
        "passed": sum(1 for e in evaluations if e["passed"]),
        "all_passed": all(e["passed"] for e in evaluations),
    }


@node
def campaign(cases_dir: Path, tolerance: float = 0.5) -> dict:
    cases = sorted(cases_dir.glob("*.csv"))  # plain call: sequential
    sims = [simulate.submit(c) for c in cases]  # concurrent map
    evals = [evaluate.submit(s, tolerance) for s in sims]  # futures = edges
    return merge.submit(gather(evals))  # no .result() wait


run = execute_flow(campaign, Path("cases"), options=RunOptions(max_workers=16, log="runs"))
run.result, run.run_id, run.status, run.log, run.duration_ms, run.failed_nodes
```

Run semantics — the run boundary, plain versus `.submit()` calls, retry/timeout
policy, dependency edges, future consumption and `gather` shapes, drain and
failure behaviour, nested nodes, log records, and process-pool limits — are
owned by the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md)
and the [node-body contract](/packages/flow/docs/breakdown/02-architecture/node-body-and-future-consumption.md).
The `Run`/`RunOptions` surface is in the API reference below.

CPU-bound campaigns swap threads for processes:

```python
from sequence_extensions.flow import ProcessGraphPool, RunOptions, execute_flow

with ProcessGraphPool() as pool:  # worker processes instead of threads
    run = execute_flow(campaign, cases_dir, options=RunOptions(pool=pool))
```

Two examples of the log's shape (from the acceptance test's campaign — six cases, one flaky):

```json
{"seq": 3, "schema": 2, "record": "node", "run_id": "campaign-20261013T101500-1a2b3c4d", "node": "simulate", "path": ["campaign", "simulate"], "attempt": 1, "parent_attempt": 1, "status": "error", "args": [{"path": "cases/case_3.csv", "sha256": "…"}], "error": {"type": "RuntimeError", "message": "transient simulator crash on case_3"}, "worker": "graph-worker_2"}
{"seq": 4, "schema": 2, "record": "node", "run_id": "campaign-20261013T101500-1a2b3c4d", "node": "simulate", "path": ["campaign", "simulate"], "attempt": 2, "parent_attempt": 1, "status": "ok", "args": [{"path": "cases/case_3.csv", "sha256": "…"}], "result": {"case": "case_3", "score": 0.3}, "worker": "graph-worker_2"}
```

For wrapping real simulators (subprocess timeouts, `sbatch`-and-poll for HPC), see the recipes in [packages/runner/docs/hpc-recipes.md](/packages/runner/docs/hpc-recipes.md).

## Run options

There is no global configuration: everything a run needs travels with the `execute_flow` call. Field defaults and precedence are owned by the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md); the API reference below has the per-field table.

```python
from sequence_extensions.flow import NodePolicy, RunOptions, execute_flow

run = execute_flow(
    campaign,
    Path("cases"),
    options=RunOptions(
        max_workers=8,  # default 16
        log="output/runs",  # default "runs"; None disables
        summary=False,  # log item counts for long containers
        fixed_clock=False,  # reference mode (see below)
        retries=0,  # run-level retries (one log per attempt)
        timeout=None,  # run-level wall budget
        node_defaults=NodePolicy(  # defaults for nodes that left a value unset
            retries=2,
            retry_delay_seconds=0.5,
            timeout=30.0,
        ),
        node_policies={"simulate": NodePolicy(timeout=60.0)},  # plan overrides
    ),
)
```

Resolution precedence (exact-identity plan policy over name-wide plan policy,
then the `@node` keyword, `node_defaults`, and the built-in default) is owned by
the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md);
the per-occurrence rule is in [override an input for one node occurrence](/packages/flow/docs/breakdown/01-product/use-cases/planning/override-an-input-for-one-node-occurrence.md).

`fixed_clock = true` opts a run into **reference mode**: an identical run
produces a byte-identical log, with the run id pinned to `<node>-fixed`. The
pinned fields, canonical order, retry rejection, and path exclusivity are owned
by the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md).

## Plan document

A `flow-plan/2` JSON document is the whole run configuration: the root parameters with bound values, every node (id, name, kind, path, instance, effective policy, parameters), the edges, and the run `options`. It never selects the flow — that stays with the caller, outside the document.

```python
import json
from pathlib import Path

from sequence_extensions.flow import (
    NodeIdentity,
    RunOptions,
    apply_override,
    execute_plan,
    jsonable,
    plan_document,
    plan_manifest,
)

document = plan_document(campaign, Path("cases"), options=RunOptions(max_workers=8))
manifest = plan_manifest(document)  # same shape, every value stripped
edited = apply_override(
    document,
    {
        "nodes": [
            # Name-wide: every evaluate occurrence.
            {"name": "evaluate", "params": [{"name": "tolerance", "value": 0.7}]},
            # Exact identity: only the second evaluate occurrence.
            {
                "name": "evaluate",
                "path": ["campaign", "evaluate"],
                "instance": 2,
                "params": [{"name": "tolerance", "value": 0.9}],
            },
        ]
    },
)
Path("before.json").write_text(json.dumps(jsonable(document)))
Path("after.json").write_text(json.dumps(jsonable(edited)))

Path("plan.json").write_text(json.dumps(jsonable(edited)))
run = execute_plan(campaign, json.loads(Path("plan.json").read_text()), log="runs")
```

The capabilities — preview the graph, extract settable inputs, override one
occurrence, see an override's effect, and diff two plan exports — are owned by
[see a flow](/packages/flow/docs/breakdown/01-product/use-cases/planning/see-a-flow-before-it-runs.md),
[extract](/packages/flow/docs/breakdown/01-product/use-cases/planning/extract-what-a-flow-can-be-tuned-with.md),
[override](/packages/flow/docs/breakdown/01-product/use-cases/planning/override-an-input-for-one-node-occurrence.md),
[see an override's effect](/packages/flow/docs/breakdown/01-product/use-cases/planning/see-an-override-s-effect-before-the-run.md),
and [diff two plan exports](/packages/flow/docs/breakdown/01-product/use-cases/planning/diff-two-plan-exports.md). The function
contracts and wire shape are in the API reference below.

## API reference

## `ProcessGraphPool`

`class ProcessGraphPool(GraphPool)` — evaluate a `GraphFuture` graph with a bounded **process** pool: same `bind` / `result` / context-manager surface as `GraphPool`, workers are processes. The fix for CPU-bound node bodies, which the GIL serializes under a thread pool.

```python
from sequence_extensions.flow import ProcessGraphPool, RunOptions, execute_flow, gather, node

items = range(8)


@node
def cpu_heavy(i):
    return sum(n * n for n in range(i))


@node
def campaign(items):
    futures = [cpu_heavy.submit(i) for i in items]  # dispatched to worker processes
    return gather(futures)  # no .result() wait


with ProcessGraphPool(max_workers=4) as pool:
    run = execute_flow(campaign, items, options=RunOptions(pool=pool, log="runs"))
```

The root node body runs on the driver (the parent process); that is where
process-mode fan-out is built, and it cannot wait on a future either. A body
already running inside a process worker cannot submit or return a live future.

- **`__init__(max_workers=None)`** — worker process count; `None` keeps the executor's own default (the CPU count).
- **Contract:** pickle transport, parent-side record replay, dependency handling, process-worker limits, and start-method differences are owned by the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md). An unpicklable payload still names `ProcessDispatchError` and records `skipped` / `dispatch failed`.

---

## `flow`

The engine has one composable primitive and one explicit run boundary.

```python
from pathlib import Path

from sequence_extensions.flow import NodePolicy, RunOptions, execute_flow, gather, node


@node(retries=2, retry_delay_seconds=0.1, timeout=60.0)
def simulate(case): ...


@node
def evaluate(sim, tolerance): ...


@node
def merge(evaluations):
    return {"count": len(evaluations)}


@node
def campaign(cases_dir):
    cases = sorted(cases_dir.glob("*.csv"))
    sims = [simulate.submit(c) for c in cases]
    return merge.submit(gather([evaluate.submit(s, 0.5) for s in sims]))


run = execute_flow(campaign, Path("cases"), options=RunOptions(max_workers=8, log="runs"))
run.result, run.run_id, run.status, run.log, run.duration_ms
```

### `@node` — policy around a function

```python
@node(retries=2, retry_delay_seconds=0.5, timeout=30.0, name="simulate")
def simulate(case): ...
```

| Keyword | Default | Meaning |
| --- | --- | --- |
| `retries` | `0` | additional attempts after a failed one (`2` means up to 3); the attempt loop is iterative, so a large zero-delay count cannot recurse. |
| `retry_delay_seconds` | `0.0` | backoff delay between attempts (a timer; no worker is held). |
| `timeout` | `None` | wall budget for ONE attempt; the body runs in its own thread and a returned future gets the remaining budget as a timer; raises `NodeTimeoutError`. |
| `name` | function name | node name used in the run id, records, and discovery. |

- `@node` returns a `NodeFunction`: still callable, and additionally `.submit(...)` schedules on the current run's pool and returns a `FlowFuture`.
- Direct calls run inline; inside a node body an unsettled call returns a `FlowOutcome` to return rather than block. Futures as dependency edges, `.submit()`, composite nodes, `BaseException` wrapping, and policy resolution are owned by the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md).
- A node may return a value or a future; a returned future (`submit()` or `gather(...)`) is awaited by that node's attempt and frees the worker. `.result()` on an incomplete future inside a node body (root or worker) raises `RuntimeError` with guidance instead of deadlocking. The guard covers `FlowFuture`/`FlowOutcome`; `.future.result()`, `.exception()`, `wait`/`as_completed`, plain futures, and threads a body starts itself are not inspected.
- `gather(value)` returns one future for `value` with its futures replaced by their results. Containers keep their shape at any depth — `{"a": submit(1)}` resolves to `{"a": 1}`; lists, tuples, dicts, sets and namedtuples included, and dict keys are kept as-is. Any other `Mapping` resolves to a plain dict; orderable tuple subclasses keep their type. A bare future resolves to a one-element list, any other iterable to a list, and `[]` is accepted. `gather` needs an active run (it raises `RuntimeError` outside one). Return it from a node or pass it as a dependency (`merge.submit(gather(evals))`). A node returning a list/dict containing futures is rejected; wrap it with `gather`.

### `execute_flow` — the run boundary

```python
run = execute_flow(node, *args, options=RunOptions(...), **kwargs)
```

| `RunOptions` field | Default | Meaning |
| --- | --- | --- |
| `name` | root node name | run name; prefixes the run id and `run_start.node`. |
| `max_workers` | `16` | thread pool size for the run's `submit()` calls. |
| `log` | `"runs"` | directory for `<run_id>.jsonl`; `None` disables the file. |
| `summary` | `False` | log item counts for long containers instead of items. |
| `fixed_clock` | `False` | reference mode: byte-identical logs for identical runs. |
| `pool` | `None` | a caller-owned pool (`GraphPool` / `ProcessGraphPool`); never settled by the run. |
| `retries` | `0` | run-level retries; one run file per attempt, each with its own id. |
| `retry_delay_seconds` | `0.0` | backoff between run attempts. |
| `timeout` | `None` | wall budget for the whole attempt; on expiry the pool is cancelled and `run_end` records `timeout`. |
| `node_defaults` | `None` | `NodePolicy` for nodes whose decorator left a value unset. |
| `node_policies` | `None` | `{node or NodeIdentity: NodePolicy}`; an exact identity wins over a name, and either wins over an explicit `@node` keyword. |
| `parameters` | `None` | `{node or NodeIdentity: {param: value}}`; fills omitted node parameters. Exact identity wins over name; a value bound in code still wins. |

- Returns a `Run`: `result`, `run_id`, `node`, `status` (`ok` / `error` / `timeout`), `log`, `duration_ms`, `attempt`, `started`, `ended`, `error`, `failed_nodes`.
- `failed_nodes` is a tuple of node paths whose settled future carries an exception, plus never-attempted nodes the graph cancelled behind a failed dependency, including fire-and-forget children; `status` stays the root verdict. Failure handling and `.run` attachment are owned by the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md).
- `options` is a reserved keyword; pass a node parameter with that name positionally. `execute_plan` binds root parameters from the plan, so a root parameter named `options` travels positionally there too.
- `execute_flow` is a top-level entry point and its first argument must be a `@node` (`NodeFunction`). Calling it inside an active run or a process worker raises, and a thread a node body starts does not inherit the run `ContextVar`; `node.submit()` outside an active run also raises. The engine rules are owned by the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md).

### Lifecycle

Run ids keep the form `<name>-<UTC timestamp>-<short uuid>` (`<name>-fixed` in reference mode). Drain-on-return, failure cancellation, caller-owned pools, concurrent runs, and abandoned attempts are owned by the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md).

### Configuration

There is no global configuration: run-level knobs travel with `execute_flow` (`RunOptions`), and node defaults come from `node_defaults`, the decorator, or the plan's per-node policy. Resolution and precedence are owned by the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md); plan identity rules are owned by [override an input for one node occurrence](/packages/flow/docs/breakdown/01-product/use-cases/planning/override-an-input-for-one-node-occurrence.md).

```python
RunOptions(
    max_workers=8,
    log="output/runs",
    summary=True,
    fixed_clock=False,
    node_defaults=NodePolicy(retries=2, retry_delay_seconds=0.5, timeout=30.0),
    node_policies={"simulate": NodePolicy(timeout=60.0)},
)
```

### Plan document — `flow-plan/2`

One JSON document is the whole run configuration: root parameters with bound values, every node, the edges, and the six run options. Flow selection is not part of it.

```json
{
  "schema": "flow-plan/2",
  "parameters": [
    {"name": "cases_dir", "type": "Path", "required": true, "default": null,
     "value": {"path": "cases", "sha256": null}}
  ],
  "nodes": [
    {"id": 0, "name": "score", "kind": "node", "path": ["campaign", "score"], "instance": 1,
     "policy": {"retries": 0, "retry_delay_seconds": 0.0, "timeout": null},
     "params": [
       {"name": "scale", "type": "float", "required": false,
        "default": 1.0, "value": 1.0}
     ]}
  ],
  "edges": [{"from": 0, "to": 1}],
  "options": {
    "max_workers": 16, "summary": false, "fixed_clock": false,
    "retries": 0, "retry_delay_seconds": 0.0, "timeout": null
  }
}
```

- `plan_document(node, *args, options=None, **kwargs)` — the plan pass only: it binds the discovered graph claim-only (`bind(..., dispatch=False)`), so no executor is created and no node body runs. `options` is always concrete (`max_workers=16`, `summary=false`, `fixed_clock=false`, run-level retries/backoff, `timeout=null`); `log`, `name`, `pool`, `node_defaults`, and `parameters` are runtime-only. Values stay raw Python until `jsonable`.
- `plan_manifest(document)` — the same shape with every root and node `value` stripped; the stable "what runs" projection.
- Every node entry carries a canonical identity: `name`, `path` (the node-name chain from the run root, inclusive), and `instance` (the 1-based occurrence among submissions with the same `(name, path)` in **submission order**). The plan pass and a real run execute the same root body, so both reproduce it; post-order document order does not change `instance`. `NodeIdentity(name, path, instance)` is the public representation.
- `apply_override(document, override)` — merges root `parameters`, node `params`, partial node `policy`, and partial `options` into a deep copy. A node entry with both `path` and `instance` targets exactly one occurrence; omitting both keeps the legacy name-wide behavior (every occurrence); providing only one is an error. An unknown root param, node, identity, node param, policy key, or option key raises `ValueError` before execution.
- `execute_plan(node, document, *, options=None, log=None)` — validates `schema`, decodes `{path, sha256}` back to `Path` when the type ends in `Path`, rejects missing required root values, binds root parameters, builds the node registry and `RunOptions.node_policies` (keyed by identity when the entry has `path`+`instance`, else by name), overlays `options=`/`log=`, then calls `execute_flow`. At submit the run computes the same identity. `log=None` does not override the default (`"runs"`).
- Exported plan documents are JSON text; diffing them is left to external tools. The engine ships no plan-diff function.

```python
import json
from pathlib import Path

from sequence_extensions.flow import (
    NodeIdentity,
    RunOptions,
    apply_override,
    execute_plan,
    jsonable,
    plan_document,
    plan_manifest,
)

document = plan_document(campaign, Path("cases"), options=RunOptions(max_workers=8))
manifest = plan_manifest(document)
edited = apply_override(
    document,
    {
        "nodes": [
            {"name": "evaluate", "params": [{"name": "tolerance", "value": 0.7}]},
            {
                "name": "evaluate",
                "path": ["campaign", "evaluate"],
                "instance": 2,
                "params": [{"name": "tolerance", "value": 0.9}],
            },
        ]
    },
)
Path("before.json").write_text(json.dumps(jsonable(document)))
Path("after.json").write_text(json.dumps(jsonable(edited)))
Path("plan.json").write_text(json.dumps(jsonable(edited)))
run = execute_plan(campaign, json.loads(Path("plan.json").read_text()), log="runs")
```

### Plan JSON Schema

`sequence_extensions.flow.plan_schema()` returns the normative machine-readable
definition of a fully-emitted `flow-plan/2` document, as a JSON Schema **draft
2020-12** object. The checked-in artifact is
`packages/flow/src/sequence_extensions/schemas/flow-plan-2.schema.json` and is
shipped inside
the wheel; regenerate it with:

```python
import json

from sequence_extensions.flow import plan_schema

print(json.dumps(plan_schema(), indent=2))
```

The artifact must equal `json.dumps(plan_schema(), indent=2) + "\n"`. A drift
test (`packages/flow/tests/test_plan_schema.py`) fails if it diverges. The schema
describes the strict, fully-emitted profile. `execute_plan()` still accepts
looser input: omitted `parameters`, `options`, `policy`, and per-node `params`
fall back to defaults or empty values.

### The run log — the executed truth

One JSON-lines file per run (schema 3). Record kinds:

- `run_start` — `run_id`, `node`, `attempt`, `started`, `version`, args/kwargs.
- `node` — one record per attempt: `node`, `path` (the node-name chain), `instance` (the 1-based occurrence among submissions sharing `(node, path)`), `attempt`, `parent_attempt`, `status` (`ok` / `error` / `timeout` / `skipped`), `dependencies` (the upstream producer identities the attempt waited on, as `{node, path, instance}` objects ordered by `(path, instance)`), inputs, timing, `worker`, result/error. An executed attempt also carries `policy` — `{retries, retry_delay_seconds, timeout, source}` where `source` maps each field to `node` (explicit `@node` keyword), `flow` (`RunOptions.node_defaults`), `plan` (`RunOptions.node_policies` override), or `builtin`. A `skipped` record carries `instance`, `dependencies`, and `reason` (`cancelled (run failed)`, `dispatch failed`, or `dependency failed`) but no policy: it never executed.
- `run_end` — `status` (`ok` / `error` / `timeout`), result/error.

```json
{"seq": 2, "schema": 3, "record": "node", "run_id": "campaign-…", "node": "simulate", "path": ["campaign", "simulate"], "instance": 1, "attempt": 1, "parent_attempt": 1, "status": "error", "dependencies": [], "policy": {"retries": 1, "retry_delay_seconds": 0.0, "timeout": null, "source": {"retries": "node", "retry_delay_seconds": "node", "timeout": "builtin"}}, "error": {"type": "RuntimeError", "message": "flaky"}, "worker": "graph-worker_1"}
{"seq": 3, "schema": 3, "record": "node", "run_id": "campaign-…", "node": "evaluate", "path": ["campaign", "evaluate"], "instance": 1, "attempt": 1, "parent_attempt": 1, "status": "ok", "dependencies": [{"node": "simulate", "path": ["campaign", "simulate"], "instance": 1}], "policy": {"retries": 0, "retry_delay_seconds": 0.0, "timeout": null, "source": {"retries": "builtin", "retry_delay_seconds": "builtin", "timeout": "builtin"}}, "result": {"score": 0.3}, "worker": "graph-worker_1"}
```

Reading:

- `RunLog.records(path)` — the whole log, in file order.
- `RunLog.filter(records, record=..., node=..., status=..., attempt=..., path=...)` — selection. `run_start` also carries `node`, so add `record="node"` when only attempts are wanted.
- `RunLog.summarize(path)` — per-path account (`attempts`, `statuses`, `status`, `duration_ms`) plus the run verdict.
- `RunLog.diff(a, b, exclude=DIFF_EXCLUDE)` — semantic comparison; identity is `(path, parent_attempt, attempt, instance, inputs)` for nodes and the kind for run records. Repeated records with the same identity are a multiset: the nth copy carries `occurrence: n` (the first omits it). `DIFF_EXCLUDE` drops order, run identity, wall-clock, and worker; pass a replacement set to compare more or less.

`jsonable` marks cyclic and over-deep containers, maps non-finite floats to `{"float": "nan" | "inf" | "-inf"}`, disambiguates colliding dict keys, and describes unprintable objects. The writer emits strict JSON (`allow_nan=False`) and UTF-8 bytes that survive lone surrogates.

Reference mode (`fixed_clock=True`) buffers records and writes them at close so identical runs produce byte-identical files for reference storage. The pinned fields, canonical order, retry rejection, and path exclusivity are owned by the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md).

### Example campaign

```python
from pathlib import Path

from sequence_extensions.flow import RunOptions, execute_flow, gather, node


@node(retries=2, retry_delay_seconds=0.05)
def simulate(case: Path) -> dict: ...


@node
def evaluate(sim: dict, tolerance: float) -> dict: ...


@node
def campaign(cases_dir: Path, tolerance: float = 0.5) -> list:
    cases = sorted(cases_dir.glob("*.csv"))
    sims = [simulate.submit(c) for c in cases]
    evals = [evaluate.submit(s, tolerance) for s in sims]
    return gather(evals)


run = execute_flow(
    campaign,
    Path("cases"),
    options=RunOptions(max_workers=8, log="runs"),
)
print(run.result, run.status, run.log)
```
