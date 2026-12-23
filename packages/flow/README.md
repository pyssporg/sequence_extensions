# flow — the mini flow engine

**Section home:** code under `src/sequence_extensions/flow/`; tests under `tests/`.

The audit-first engine built directly on the [futures library](../futures/README.md):
`@node` wraps a function with policy, a mutable `FlowGraph` carries structure,
a `FlowExecutor` resolves and runs it, and node handles passed as arguments
become dependency edges. Code lives in
[`src/sequence_extensions/flow/`](src/sequence_extensions/flow/).

## Public names

- `@node` — retry, backoff, timeout, payload capture, and `auto_resolve` policy around a function; calls return lazy `RecursiveFuture` handles.
- `gather` — one future handle for a value with every handle replaced by its result.
- `FlowGraph` — mutable graph state and occurrence metadata (`nodes`, `find`, `records`, `blocked_frontier`, `has_unresolved_nodes`); node metadata is unexported.
- `FlowExecutor` — lazy_root, construct, resolve, enable_auto_resolve, override, reset_overrides, export_plan, and run.
- `Run` — one run's result, identity, status, log, duration, error, and failed nodes.
- `RunLog` — the JSON-lines run log reader/writer: `records`, `filter`, `summarize`.
- Only the current `flow-plan/4` override-and-exploration document and its published JSON Schema under `sequence_extensions.schemas`; older markers fail explicitly.

## Where to look

- Semantics, run options, the plan document, and per-symbol contracts: [reference](docs/reference.md).
- Runnable tours: [`examples/README.md`](examples/README.md) — the shared CLI
  [`examples/cli.py`](examples/cli.py) and small example modules `overview.py`,
  `inspection.py`, `planning.py`, `graph_members.py`, `gather_shapes.py`,
  `policies.py`, `run_log.py`, `process_nodes.py`, `shared_pool.py`,
  `cancel.py`, and `campaign.py`.
- Current-state engine design: [flow engine — one node primitive](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md).
- Tests: [`tests/`](tests/).

## Boundaries

The run log is the executed truth of a run; re-running is a fresh run. The
engine adds no third-party runtime dependency and imports and declares only the
futures library. The public symbols and [flow-plan/4 wire contract](docs/breakdown/02-architecture/flow-plan-4-is-the-wire-contract.md)
cross the engine's library border; the layer order and one-way rule live in the
[architecture document](/docs/architecture.md).

## Breakdown

The package breakdown is authoritative for flow: [package breakdown](/packages/flow/docs/breakdown/README.md).
Cross-package facts live in [Architecture](/docs/architecture.md).
