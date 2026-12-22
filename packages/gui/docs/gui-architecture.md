# Architecture and wire contract

Current-state facts live in the [GUI breakdown](/packages/gui/docs/breakdown/README.md); this
document is derived implementation narrative.

The GUI is a thin, offline, local presentation layer around the
`sequence_extensions` flow engine. The process split, subprocess isolation, path
confinement, and the one-way engine border are owned by
[how the GUI is split into processes](/packages/gui/docs/breakdown/02-architecture/how-the-gui-is-split-into-processes.md),
[why every job runs in a subprocess](/packages/gui/docs/breakdown/02-architecture/why-every-job-runs-in-a-subprocess.md),
[how project paths are confined](/packages/gui/docs/breakdown/02-architecture/how-project-paths-are-confined.md),
and [how the GUI stays decoupled from the engine](/packages/gui/docs/breakdown/02-architecture/how-the-gui-stays-decoupled-from-the-engine.md).
Explicit code bindings are not overridable; the override route and its
precedence are owned by [how overrides reach the engine](/packages/gui/docs/breakdown/02-architecture/how-overrides-reach-the-engine.md)
and [override an input for one node occurrence](/packages/flow/docs/breakdown/01-product/use-cases/planning/override-an-input-for-one-node-occurrence.md).

## Wire contract

The only run configuration is the engine's `flow-plan/3` graph document. The
GUI does not mirror that document as models. `schema.py` validates plans against
the engine's published JSON Schema (draft 2020-12,
`packages/flow/src/sequence_extensions/schemas/flow-plan-3.schema.json`), and the plan travels as
a plain dict. Parameter and policy form metadata are derived from that same
artifact.

- Plan document — `schema`, `parameters`, `nodes`, `edges`. There is no `root`
  and no options block; flow selection and executor settings are external.
- `Param` — `name`, `type`, `required`, `default`, optional `value`,
  `read_only`, and `reason`. Node — `id`, `name`, `kind`, `path`, `instance`,
  `auto_resolve`, `policy`, `params`; edge — `from`/`to` and optional `param`;
  policy — `retries`, `retry_delay_seconds`, `timeout`, and optional
  `save_payloads`.
- The plan is a pure engine document: no GUI annotation keys are added, and
  `to_engine_plan()` returns a deep copy (the name is kept). The browser derives
  display metadata from `read_only`/`reason` and keeps provisional snapshots in
  a separate inspection map.
- `JobRequest` — `flow_file`, optional `flow_name`, optional `plan` (a raw
  imported or edited `flow-plan/3` document). `ResolveRequest` adds optional
  `target` (`ResolveTarget` with `name`, optional `path` list, and optional
  `instance`); its validator requires `path` and `instance` both or neither and
  an `instance` of at least 1. `WorkerRequest` adds `mode` (`plan`, `execute`,
  `discover`, or `resolve`) and `log_dir`; `WorkerResult` carries `flow_name`,
  `available_flows`, `plan`, `resolved` (`ResolvedNode` snapshots with `name`,
  `path`, `instance`, `provisional`, `value`), `run`, `warnings`, `error`, and
  timings. `PlanResult`, `DiscoverResult`, `ResolveResult`, and `ExecuteResult`
  are mode-specific `WorkerResult` subclasses that narrow `mode`.

## Worker protocol

Invocation (the engine resolves relative paths against the flow file's
directory; there is no separate `cwd` field):

```
python -m seq_ext_gui.worker <request.json> <result.json>
```

`request.json` is a `contracts.WorkerRequest`; `result.json` is a
`contracts.WorkerResult`. The worker always writes a result file, exits 0 on a
handled flow error (`ok=false`) and non-zero only for catastrophic failures.
Nothing else is written to stdout/stderr except a short traceback on crash.

`log_dir` is an absolute per-job directory chosen by `jobs.py`. `engine.execute`
passes it as `log=` to `run_flow`; `jobs.py` tails the single `*.jsonl` file for
SSE. Resolve jobs write no run log.

## engine.py

`seq_ext_gui.engine` is a thin adapter over the public headless API
`sequence_extensions.flow_runner.headless` (`load_flow_module`, `select_flow`,
`require_plan_document`, `run_flow`, `HeadlessRun`, `resolve_flow`,
`HeadlessInspection`, `json_safe`, `project_run`). Shared helpers load the
module with the flow file's parent as cwd (`_loaded_module`), gate the request
plan (`_gate_document`), and project errors (`_error_result`); the adapter keeps
only GUI policy: worker request/result shapes, root-seed decode, seed-edit
override detection, JSON-Schema validation, and error/timing mapping.

```python
def plan(request: WorkerRequest) -> PlanResult
def discover(request: WorkerRequest) -> DiscoverResult
def execute(request: WorkerRequest) -> ExecuteResult
def resolve(request: WorkerRequest) -> ResolveResult
```

`discover` loads the flow module with `load_flow_module` and returns node cards
from `find_nodes`; it executes no node body.

`plan` composes the root and builds the plan without executing child node bodies:

1. If `request.plan` is present, `require_plan_document` requires
   `flow-plan/3`; an incomplete seed is accepted and a complete document is also
   JSON-Schema validated (`_gate_document`).
2. `load_flow_module` imports the flow file by path with its parent as cwd and
   `select_flow` picks `request.flow_name` or the only node. Ambiguity returns
   `ok=false` with `available_flows` from the shared selection error.
3. `_root_parameters` decodes the seed's root `parameters` with `decode_value`; a
   missing required or unknown root parameter is `ok=false`.
4. `run_flow(..., root_inputs=root_kwargs, cwd=flow_parent, plan_only=True)` creates
   the root handle with `FlowExecutor.lazy_root`, builds the graph with
   `FlowExecutor.construct`, and returns the base `flow-plan/3`
   document from `export_plan`.
5. `_override_from_plan` diffs the seed's nodes against that fresh document by
   exact node identity `(name, path, instance)`, decoding values through the
   fresh parameter type. Only values, policy fields, or `auto_resolve` flags
   that differ from the fresh plan are emitted; read-only parameters and stale
   identities are skipped with a warning. Root parameters are not re-emitted
   because fresh construction already received them. A root-only seed therefore
   needs one `run_flow` call. When node edits produce a non-empty override,
   `run_flow(..., document=fresh, overrides=[override], plan_only=True)` applies
   parameter/policy edits through `FlowExecutor.override` and the `auto_resolve`
   flag through the headless node override, then exports the edited document.
6. Return the pure plan dict: values are JSON-safe, and engine `read_only` and
   `reason` fields pass through unchanged.

`execute`:

7. Require `request.plan`; otherwise `EngineError("execute requires a plan")`.
8. `_gate_document` requires and validates the document; `to_engine_plan` returns
   a deep copy.
9. `run_flow(..., document=document, log=request.log_dir, cwd=flow_parent)` calls
   `FlowExecutor.lazy_root(node, plan=document)`,
   `FlowExecutor.construct(handle, plan=document, expand=True)`, and
   `FlowExecutor.run`, so the document is authoritative and re-planning does not happen.
10. On success the run projection is `HeadlessRun.to_dict()["run"]`; on a flow
    exception `exc.run` is projected through the headless `project_run` helper
    and the error, type, and traceback are reported. Never swallow. `run.result`
    passes through the headless projection's deterministic JSON-safe conversion.

`resolve`:

11. Require `request.plan`; otherwise `EngineError("resolve requires a plan")`.
12. `_gate_document` requires and validates the document; `to_engine_plan` returns
    a deep copy.
13. A `target` becomes a mapping carrying `name` and whichever of `path` and
    `instance` were given. `resolve_flow(..., document=document, target=target,
    cwd=flow_parent)` builds the graph from the document, resolves the target
    occurrence or the `auto_resolve` frontier, and returns a
    `HeadlessInspection`; no run log is written.
14. Success returns the pure `inspection.plan` and `resolved` snapshots from
    `inspection.nodes`; errors use the same projection as the other modes.

`run_flow` and `resolve_flow` `cwd` is process-global and restored on exit. The
GUI always loads and runs with the flow file's parent as cwd, so the request has
no separate `cwd`.

### Parameter editability

- The engine marks a parameter `read_only` with a `reason` when flow code binds
  it explicitly or another step supplies it; the GUI shows those disabled with
  that reason.
- Root parameters and unbound node parameters stay editable.
- `kind="gather"` nodes: no parameters.
- Edits are keyed by node identity `(name, path, instance)`, so an edit hits
  exactly one occurrence. The GUI emits no name-wide overrides. A stale or
  missing identity is skipped with a warning rather than applied name-wide.

## HTTP API (all JSON, same origin)

| Method | Path | Body / result |
|---|---|---|
| GET | `/api/health` | `HealthResponse` |
| GET | `/api/schema` | parameter and policy form metadata from the published `flow-plan/3` schema |
| PUT | `/api/root` | `{"path": str}` -> `HealthResponse`; switches the active root |
| GET | `/api/tree?path=` | `TreeResponse`; dirs plus `*.py`/`*.json` files, hidden entries and `__pycache__`/`.git`/`.venv`/`runs`/`.seq_ext_gui` skipped |
| GET | `/api/file?path=` | `FileContent`; read `.py`/`.json` under the project root |
| POST | `/api/evaluate` | `JobRequest` -> `PlanResult`; composes the root, not child node bodies |
| POST | `/api/discover` | `JobRequest` -> `DiscoverResult`; imports the module and returns node cards |
| POST | `/api/resolve` | `ResolveRequest` -> `ResolveResult`; can execute dependencies and write artifacts, but no run log |
| POST | `/api/execute` | `JobRequest` -> `{"job_id": str}`; writes a run log and finishes with an `ExecuteResult` |
| GET | `/api/jobs/{id}` | `JobStatus` |
| GET | `/api/jobs/{id}/events` | SSE: `status` | `log` | `done` events |
| POST | `/api/jobs/{id}/cancel` | `JobStatus`; kills the process group |

There is no project-file write endpoint: the GUI does not save project files. All
`path`/`flow_file` values are resolved against the configured project root;
anything outside it is rejected with HTTP 400; `ValueError` maps to 400 and an
unknown job id to 404. `project_root` comes from `seq-ext-gui --project-root`,
else `SEQ_EXT_GUI_PROJECT_ROOT`, else the current directory. `PUT /api/root`
replaces it at runtime; browsing and new jobs follow the active root, while a
running job keeps the root it started with.

SSE event shapes:

```
event: status
data: {"state": "running"}          (also queued/succeeded/failed/cancelled)

event: log
data: {"record": {...}}             (one parsed JSONL run-log record)

event: done
data: {"state": "succeeded", "result": {...WorkerResult}}
```

The stream closes after `done`. Late subscribers get the current status first.

## Frontend

The two-panel layout, file tree, toolbar, graph, parameter widgets, and policy
editor are owned by
[what the browser UI consists of](/packages/gui/docs/breakdown/03-implementation/what-the-browser-ui-consists-of.md).
The static front end is `index.html`, `styles.css`, `app.js` (controller and
UI), `plan.js` and `run.js` (pure ES modules), and `graph.js` (`buildGraphView`,
identity-keyed selection, and SVG layout).
The policy editor's fields come from `/api/schema`, which serves the published
schema's `$defs/policy` form metadata.

The request payload is `{flow_file, flow_name, plan}`. Discovery imports the
module. Selecting a flow card (or a single-flow module's auto-selection) builds
a root draft with `buildRootPlan(card)` and immediately calls `/api/evaluate` to
compose the root without executing child node bodies. These actions never call
`/api/resolve` or `/api/execute`. Root-input edits use a 300 ms timer to coalesce
changes into one latest-value evaluation. The graph stays visible with
`building plan…` or `synchronizing plan…` transient status. Execute, Export, and
Resolve wait for current successful synchronization; export then downloads
`planDocument(state.plan)` as `plan.json` (a deep copy).

Import requires `schema === "flow-plan/3"`, follows discovery replacements until
one current inventory generation is available, infers the root when possible,
applies the imported values, and automatically reconciles through evaluation.
Import may precede flow-file selection: `selectFile` retains the existing draft
through discovery, infers its root from current inventory, and then evaluates it.
Single-node auto-selection does not replace an existing imported draft. Node
parameter, policy, and `auto_resolve` edits remain current local edits when idle.
During planning they invalidate the old response and schedule automatic
reconciliation. During resolution they invalidate only the outdated completion
and mark the inspection overlay stale; they do not require an unnecessary plan
evaluation. A monotonic `planToken` prevents outdated planning or resolution
responses from overwriting newer edits.

The same `state.plan` drives the graph, editor, export, resolve, and execute.
`applyPlan` preserves `state.selectedKey` when that occurrence still exists and
falls back to the synthetic root otherwise. Explicit **Resolve node** or
left-button double-click posts `/api/resolve` with the target identity, updates
the same plan with the returned document, and replaces `state.inspection` with
the returned occurrence snapshots. The inspection overlay derives provisional
resolved, unresolved, resolving, and stale states through `inspectionStatus` in
`graph.js`; stale or resolving entries never present an old value as current.
Node edits mark the edited occurrence and every transitive downstream inspection
entry stale through current plan edges, while unrelated and upstream values stay
current. The overlay stays outside `flow-plan/3`, and planning may
conservatively clear it. The plan stays a pure engine document; export and execution copy it without
annotation keys (`planDocument()` in the browser; `to_engine_plan()` in the
Python worker).
