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

`ext` names and three futures names (`RecursiveFuture`, `RecursivePool`, `AttemptPolicy`) are re-exported from the package root; the rest of the futures surface is imported from `sequence_extensions.futures` or its module paths (`node`, `policy`, `pool`, `mechanics`, `shape`). `flow` and `flow_runner` are imported as their own packages (`from sequence_extensions.flow import node, FlowExecutor`).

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
    CycleError,
    RecursiveFuture,
    RecursivePool,
)

from sequence_extensions.futures import mechanics
from sequence_extensions.futures.shape import snapshot

from sequence_extensions.flow import (
    node,
    gather,
    FlowGraph,
    FlowNode,
    FlowExecutor,
    Run,
    RunLog,
)

from sequence_extensions.flow_runner import (
    HeadlessRun,
    find_nodes,
    load_flow_module,
    main,
    require_plan_document,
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
| `node`, `policy`, `pool` | Futures module paths for `RecursiveFuture`, `AttemptPolicy`, `RecursivePool` (also re-exported from `sequence_extensions.futures`) |
| `RecursiveFuture` | Dependency-graph future node; override/reset change stored arguments and revision lazily |
| `RecursivePool` | Thread pool that evaluates a `RecursiveFuture` graph through `result` and `submit`; nodes are not claimed |
| `AttemptPolicy` | Frozen value object bundling a node's attempt options (`timeout`/`retries`/`retry_delay`/`on_attempt`) |
| `CycleError` | `ValueError`: the declared graph is cyclic |
| `RecursiveFuture.is_dependency`, `RecursiveFuture.iter_postorder`, `RecursiveFuture.dependency_graph`, `RecursiveFuture.validate` | Static methods on the node: the dependency predicate, the deterministic graph walks, and declared-graph validation that raises `CycleError` on a cycle |
| `RecursiveFuture.execute`, `RecursiveFuture.settle_exception`, `RecursiveFuture.settle_result`, `RecursiveFuture.cancellation_cause` | Public node execution, settlement, and cause seams: execute the current evaluation inline once with epoch guard, settle at most once (optional epoch guard), and return the nearest failed dependency exception behind a cancelled chain |
| `mechanics.normalise_exception` / `mechanics.settle_exception` | The settlement rule on the `mechanics` module path: wrap a `BaseException` as an ordinary `Exception`; settle a future at most once, swallowing the cancellation race |
| `node` | Decorator: retry, backoff, timeout, and `auto_resolve` policy around a function; callable inline and `.submit()` |
| `gather` | Resolve a container of node/future dependencies into one value, preserving container shape |
| `FlowGraph` | Mutable graph value: `nodes`, `find`, `records`, `blocked_frontier`, `has_unresolved_nodes` |
| `FlowNode` | One node occurrence: `name`, `path`, `instance`, `params`, `policy`, `auto_resolve`, `value`, `provisional`, `dependents`, `result()` |
| `FlowExecutor` | Executor service: `construct`, `resolve`, `enable_auto_resolve`, `override`, `reset_overrides`, `export_plan`, `run(cancel=...)`; owns its pool and log settings |
| `Run` | One run's account: `result`, `run_id`, `node`, `status`, `log`, `duration_ms`, `attempt`, `started`, `ended`, `error`, `failed_nodes` |
| `RunLog` | JSON-lines run-log writer and reader (`records`, `filter`, `summarize`) |
| `HeadlessRun` | One headless outcome: `flow_name`, `plan`, `run` (`None` for plan-only), `to_dict()` |
| `find_nodes` | Scan a module for `@node` callables, keyed by node name |
| `load_flow_module` | Import a flow module from a dotted name, a `.py` file, or a directory |
| `main` | The `flow-runner` CLI entry point |
| `require_plan_document` | Return `document` unchanged when its `schema` is `flow-plan/3`; raise `ValueError` otherwise |
| `run_flow` | Load, select, gate, plan/override, and optionally execute a flow; return a `HeadlessRun` |
| `select_flow` | Choose the root flow by exact `flow_name` or the module's only node |
| `__version__` | `"4.0.0"` |
