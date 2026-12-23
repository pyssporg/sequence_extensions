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

The only current run configuration is the engine's `flow-plan/4`
override-and-exploration document. `schema.py` loads only the engine-published
v4 artifact and declares no local document model. Older markers receive a clear
unsupported-version error. Documents travel as lossless plain dictionaries.
Parameter and policy form metadata comes from the current artifact.

- Plan document — `schema`, real `root`, authoritative `parameters` and
  `overrides`, cached `nodes` and `edges`, and explored `returned` relationships.
  The root selects flow unless an explicit matching `flow_name` is supplied.
  Cached metadata is display data only, never execution authority.
- Root — `id: 0`, `name`, `path`, `instance`, `auto_resolve`, and `policy`.
  Root inputs live in `parameters`; non-root parameter, policy, and
  `auto_resolve` edits use exact-identity `overrides` entries with partial fields
  preserved. `overrides` is authoritative; cached occurrence values only update
  the view.
- Values use the engine's lossless tagged encoding. The GUI deep-clones data and
  never re-encodes it, supplies policy defaults, or adds provisional values.
- `JobRequest` — `flow_file`, optional `flow_name`, optional `plan`, optional
  `root_inputs`, and `expand_auto`. `root_inputs` is only for fresh construction
  before the first valid plan. `expand_auto=False` is strict save/restore.
- `ResolveRequest` adds optional `target` (`ResolveTarget` with `name`, optional
  `path`, and optional `instance`). `WorkerRequest` adds `mode` and `log_dir`.
  Results carry the real v4 plan, root-inclusive provisional snapshots, run
  projection, warnings, errors, and additive `plan_synchronized`. Strict display
  and unsynchronized results are false; synchronized planning, Resolve, Execute,
  and actual post-run failure structure are true. `to_engine_plan()` only deep-copies.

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
only GUI policy: worker request/result shapes, fresh discovery-form decoding,
JSON-Schema validation, and error/timing mapping.

```python
def plan(request: WorkerRequest) -> PlanResult
def discover(request: WorkerRequest) -> DiscoverResult
def execute(request: WorkerRequest) -> ExecuteResult
def resolve(request: WorkerRequest) -> ResolveResult
```

`discover` loads the flow module with `load_flow_module` and returns node cards
from `find_nodes`; it executes no node body.

`plan` uses one direct runner path:

1. `_gate_document` deep-copies and validates v4 structure. Every older marker
   fails as unsupported before planning, Resolve, or Execute.
2. With no document, discovery signatures decode only fresh `root_inputs` form
   values. With a document, `root_inputs` is rejected and v4's real root selects
   the flow. An explicit mismatch fails before composition.
3. `run_flow(..., document=document, root_inputs=root_inputs, plan_only=True,
   expand_auto=request.expand_auto)` restores saved exploration for strict display
   with zero bodies, or synchronizes current code and explicit overrides before
   effective-auto expansion. Cached `read_only`, `reason`, and effective values
   never decide override authority or execution.
4. The returned v4 plan is schema-validated and returned unchanged.

`execute` requires a plan and calls the same public `run_flow` with the document
and per-job log directory. It performs no preliminary Resolve. Fresh execution
recomposes every body and writes the complete current run log. On failure, the
GUI prefers `exc.plan` when the runner attaches the actual partial post-execution
structure, validates it through the current-plan path, and returns it instead of
the stale input document. Original error and `exc.run` projection stay intact,
and no provisional values enter the plan.

`resolve` requires a plan and calls `resolve_flow` directly with the optional
occurrence identity. Targeted Resolve performs no preliminary automatic
expansion. Success returns the enlarged v4 structure and separate root-inclusive
provisional snapshots; no run log is written.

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
| GET | `/api/schema` | parameter and policy form metadata from the published `flow-plan/4` schema |
| PUT | `/api/root` | `{"path": str}` -> `HealthResponse`; switches the active root |
| GET | `/api/tree?path=` | `TreeResponse`; dirs plus `*.py`/`*.json` files, hidden entries and `__pycache__`/`.git`/`.venv`/`runs`/`.seq_ext_gui` skipped |
| GET | `/api/file?path=` | `FileContent`; read `.py`/`.json` under the project root |
| POST | `/api/evaluate` | `JobRequest` -> `PlanResult`; strict mode invokes no bodies, while effective-auto expansion can run permitted work |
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
module. Selecting a flow card (or a single-flow module's auto-selection) uses
discovery parameters only as transient `rootInputs` until `/api/evaluate`
returns the first valid v4 plan. These actions never call `/api/resolve` or
`/api/execute`. Once valid structure exists, root edits use a 300 ms timer to
coalesce into one latest-value complete-document restore. The current structure
stays visible during synchronization. Execute, Export, and Resolve wait for
current successful synchronization; export deep-clones `state.plan` without
provisional values. Execute completion applies `result.plan` to that same state
with root and descendant overrides preserved, marks prior inspection stale, and
replays run records onto the actual recomposed occurrences. Root-only Execute therefore reveals executed children after
completion, while history replay leaves the active plan unchanged. Failed
completion follows the same structural rule: actual composed children and their
failure states replace root-only structure and inspection stays stale. Completion
status uses `result.plan_synchronized`; failure before synchronization stays
saved or edited/unvalidated, while failure with a Run is synchronized. Export
after execution remains structure-only.

V4 import takes its root from `document.root.name`; an explicit mismatch fails.
Import follows discovery replacements until one current inventory generation is
available and automatically reconciles through evaluation. Import may precede
flow-file selection: `selectFile` retains that same document, applies the real
root after discovery, and evaluates it. Older plan versions are rejected as
unsupported before import changes active state. Root-input edits update
`parameters`; every other parameter, policy, and `auto_resolve` edit upserts an
exact-identity `overrides` entry while updating cached display values only.
Partial policies and dormant overrides survive.
Strict display is `saved exploration · unvalidated`; edits are
`edited · unvalidated`; successful synchronization is explicit, never inferred
from cached metadata. A monotonic `planToken` prevents stale overwrites.

The same real v4 `state.plan` drives graph, editor, export, resolve, and execute.
`planOccurrences` exposes the real root plus nodes, `occurrenceParams` adapts root
and occurrence parameters, and `buildGraphView` reads `edges` plus `returned`.
`applyPlan` preserves `state.selectedKey` when that occurrence still exists and
falls back to the real root otherwise. Root and child occurrences share
parameter, policy, `auto_resolve`, stale-traversal, and run-log behavior.
Left-button double-click or Enter on a focused root or child targets that
identity without preliminary auto expansion, updates the same enlarged plan, and
replaces `state.inspection` with root-inclusive snapshots. The overlay derives provisional
resolved, unresolved, resolving, and stale states outside `flow-plan/4`.
Transitive downstream edits invalidate resolved values while unrelated and
upstream values stay current. Run records map only by exact `node`/`path`/
`instance` identity through `nodeKey`; argument scoring and assignment
heuristics do not exist. Tagged numeric values display as exact strings and stay
read-only, so JavaScript numbers never coerce unsafe integers or erase float
form and negative zero. Unsafe discovery defaults remain exact decimal strings
and read-only until fresh construction decodes them. Export and Execute never include provisional values
(`planDocument()` in the browser; `to_engine_plan()` in the worker).
