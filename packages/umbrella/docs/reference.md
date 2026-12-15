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

`ext` names and four futures names (`GraphFuture`, `GraphPool`, `ProcessFuture`, `graph_future`) are re-exported from the package root; the rest of the futures surface is imported from `sequence_extensions.futures`. `flow` and `flow_runner` are imported as their own packages (`from sequence_extensions.flow import node, execute_flow`).

## Package exports

```python
from sequence_extensions import (
    list_ext,
    dict_ext,
    gen_ext,
    graph_future,
    GraphFuture,
    GraphPool,
    ProcessFuture,
    KeyValueTuple,
)

from sequence_extensions.flow import (
    node,
    execute_flow,
    gather,
    Run,
    RunOptions,
    NodeIdentity,
    node_key,
    NodePolicy,
    NodeFunction,
    FlowFuture,
    FlowOutcome,
    NodeTimeoutError,
    RunLog,
    DIFF_EXCLUDE,
    SCHEMA_VERSION,
    RunContext,
    ProcessGraphPool,
    ProcessDispatchError,
    DEFAULT_LOG_DIR,
    DEFAULT_MAX_WORKERS,
    UNSET,
    jsonable,
    validate_node_policy,
    current_run,
    apply_override,
    plan_document,
    plan_manifest,
    plan_schema,
    execute_plan,
)

__version__ = "3.3.0"
```

| Export | Description |
| --- | --- |
| `list_ext` | Extended `list` class with functional helpers |
| `dict_ext` | Extended `dict` class with functional helpers |
| `gen_ext` | Static helper functions for generators/iterables |
| `graph_future` | Re-export facade for the futures public names |
| `GraphFuture` | Dependency-graph future node |
| `GraphPool` | Thread pool that evaluates a `GraphFuture` graph |
| `ProcessFuture` | One bounded attempt in a child process, with timeout, retries, and cancel/kill |
| `KeyValueTuple` | `NamedTuple` with `.key` and `.value` attributes |
| `node` | Decorator: retry, backoff, and timeout policy around a function; `.submit()` |
| `gather` | One future for a value with every future replaced by its result; container shape preserved |
| `execute_flow` | Open a top-level run around a root node and return a `Run` |
| `plan_document` | Emit the `flow-plan/2` JSON document for a call — nothing executes |
| `NodeIdentity` | Canonical identity of one submitted occurrence: `(name, path, instance)` |
| `node_key` | Normalize an override key: a node name or `NodeIdentity` |
| `apply_override` | Merge parameter, node-policy, and option overrides into a document (name-wide or one identity) |
| `execute_plan` | Decode a `flow-plan/2` document and run it — the import path |
| `plan_manifest` | The same document with every `value` stripped |
| `plan_schema` | The machine-readable JSON Schema (draft 2020-12) for a fully-emitted document |
| `Run` | One run's account: result, identity, status, log, duration, error, failed nodes |
| `RunOptions` | Per-run options (pool, log, summary, fixed clock, retries, node defaults, per-node policies, parameter injection) |
| `NodePolicy` | Default retry/backoff/timeout for nodes that left a value unset |
| `NodeFunction` | The object `@node` returns: callable inline, plus `.submit()` |
| `FlowFuture` | A submitted node's future (`.result()` is rejected on an incomplete future inside a node body) |
| `FlowOutcome` | A deferred direct-call outcome; a call inside a node body returns one when it cannot wait |
| `UNSET` | Sentinel for an unspecified `RunOptions` / `NodePolicy` field |
| `DEFAULT_MAX_WORKERS` / `DEFAULT_LOG_DIR` | Built-in run defaults (`16`, `"runs"`) |
| `validate_node_policy` | Validate explicit retry/backoff/timeout values |
| `RunLog` | JSON-lines run-log writer and reader (`records`, `filter`, `summarize`, `diff`) |
| `DIFF_EXCLUDE` | Fields `RunLog.diff` drops by default: order, run identity, wall-clock, worker |
| `NodeTimeoutError` | `TimeoutError` carrying `node`, `timeout`, `attempt` |
| `ProcessGraphPool` | `GraphPool` subclass with worker processes (CPU-bound tasks) |
| `ProcessDispatchError` | A payload could not be dispatched to a worker process |
| `__version__` | `"3.3.0"` |
