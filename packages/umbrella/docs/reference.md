# sequence-extensions-flow (umbrella) — reference

The umbrella distribution `sequence-extensions-flow` installs the engine
distributions and provides the `sequence_extensions` root facade:
`sequence-extensions-ext`, `sequence-extensions-futures`,
`sequence-extensions-engine`, and `sequence-extensions-runner`. The optional
`sequence-extensions-gui` distribution arrives through the `gui` extra
(`sequence-extensions-flow[gui]`), and the base install stays zero-dependency.
The per-distribution map is in the [repository README](/README.md); the GUI
sample project is [`packages/gui/examples/imaginary_flow/`](/packages/gui/examples/imaginary_flow/).

## Package layout

The component decomposition and file-by-file map are owned by
[components](/packages/umbrella/docs/breakdown/02-architecture/components.md) and the
[implementation asset map](/packages/umbrella/docs/breakdown/03-implementation/assets.md).

`ext` names and three futures names (`RecursiveFuture`, `RecursivePool`, `AttemptPolicy`) are re-exported from the package root; the rest of the futures surface is imported from `sequence_extensions.futures`: `RecursiveGraph`, `GraphShape`, `Edge`, `FailureOrigin`, `Evaluation`, `CycleError`, `BusyStepError`, `UnavailableInputError`, `unpack`, and the graph helpers `dependency_graph`, `iter_postorder`, `snapshot`, and `validate`. `flow` and `flow_runner` are imported as their own packages (`from sequence_extensions.flow import node, FlowExecutor`).

## Package exports

```python
from sequence_extensions import (
    list_ext,
    dict_ext,
    gen_ext,
    KeyValueTuple,
    RecursiveFuture,
    RecursivePool,
    AttemptPolicy,
)

from sequence_extensions.ext import KeyValueTuple, dict_ext, gen_ext, list_ext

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

from sequence_extensions.flow import (
    node,
    gather,
    FlowGraph,
    FlowExecutor,
    Run,
    RunLog,
)

from sequence_extensions.flow_runner import (
    HeadlessInspection,
    HeadlessRun,
    find_nodes,
    load_flow_module,
    main,
    require_plan_document,
    resolve_flow,
    run_flow,
    select_flow,
)

__version__ = "4.0.0"
```

| Export | Description |
| --- | --- |
| `list_ext` | Extended `list` class with functional helpers |
| `dict_ext` | Extended `dict` class with functional helpers |
| `gen_ext` | Static helper functions for generators/iterables |
| `KeyValueTuple` | `NamedTuple` with `.key` and `.value` attributes |
| `RecursiveFuture` | One step: definition, inputs and overrides, attempt policy, hooks, direct `run()`, raw outcome, inspection and cancellation; `is_dependency` is the static dependency predicate |
| `RecursiveGraph` | Read-only graph view over one root or an iterable of roots: deterministic post-order iteration, `dependency_graph`, `validate`, `shape`/`render`/`to_dict`, and `failure_origin` |
| `RecursivePool` | Bounded evaluation pool: `submit` returns an `Evaluation` and `result` waits for the final resolved value; evaluations claim steps as they reach them |
| `AttemptPolicy` | Frozen value object bundling a step's attempt options (`timeout`/`retries`/`retry_delay`/`on_attempt`) |
| `CycleError` | `ValueError`: the declared graph or returned work is cyclic |
| `GraphShape` | Read-only shape snapshot: `roots`, `nodes`, `edges`, `dependents`, `render()`, and `to_dict()` |
| `Edge` | One scheduler-direction edge (`source` depends on or returns `target`; `kind` is `"declared"` or `"returned"`) |
| `FailureOrigin` | `(step, error)` behind a failed or cancelled step: a failed step reports itself, a cancelled step reports the step that cancelled it; `None` for direct cancellation, success, or no current outcome |
| `Evaluation` | One pool evaluation handle: `result`, `exception`, `done`, `cancelled`, `add_done_callback`, and `cancel` |
| `BusyStepError` | `RuntimeError`: a pool evaluation reached a step owned by another pool evaluation, so the later whole evaluation is rejected |
| `UnavailableInputError` | `RuntimeError`: a direct `run()` received a pending, failed, or cancelled future input, and the body does not run |
| `dependency_graph`, `iter_postorder`, `snapshot`, `validate` | Module helpers for the declared dependency mapping, deterministic post-order walk, shape snapshot, and declared-cycle validation |
| `node` | Decorator: retry, backoff, timeout, and `auto_resolve` policy around a function; calls return lazy `RecursiveFuture` handles |
| `gather` | Resolve a container of future dependencies into one future/value, preserving container shape |
| `FlowGraph` | Mutable graph value and occurrence metadata: `nodes` (unexported occurrence records), `find`, `records`, `blocked_frontier`, `has_unresolved_nodes` |
| `FlowExecutor` | Executor service: `construct`, `resolve`, `enable_auto_resolve`, `override`, `reset_overrides`, `export_plan`, `run(cancel=...)`; owns its pool and log settings |
| `Run` | One run's account: `result`, `run_id`, `node`, `status`, `log`, `duration_ms`, `attempt`, `started`, `ended`, `error`, `failed_nodes` |
| `RunLog` | JSON-lines run-log writer and reader (`records`, `filter`, `summarize`) |
| `HeadlessRun` | One headless outcome: `flow_name`, current v4 `plan` (post-execution view after a run), `run` (`None` for plan-only), `to_dict()` |
| `HeadlessInspection` | One resolved inspection: `flow_name`, `plan`, `nodes` snapshots (`name`, `path`, `instance`, `provisional`, `value`), `to_dict()` |
| `find_nodes` | Scan a module for `@node` callables, keyed by node name |
| `load_flow_module` | Import a flow module from a dotted name, a `.py` file, or a directory |
| `main` | The `flow-runner` CLI entry point |
| `require_plan_document` | Return `document` unchanged only when its `schema` is current `flow-plan/4`; every other marker raises `ValueError` |
| `resolve_flow` | Load, select, gate, plan/override, and resolve the frontier or one target occurrence without a run log; return a `HeadlessInspection` with provisional snapshots separate from the v4 plan |
| `run_flow` | Load, select, gate, plan/override, and optionally fresh-recompose and execute a flow with a complete current log; return a `HeadlessRun` with the post-execution override-and-exploration view |
| `select_flow` | Choose the root flow by exact `flow_name` or the module's only node; v4 document-root selection belongs to the headless planning path |
| `__version__` | `"4.0.0"` |
