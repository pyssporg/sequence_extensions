# flow — the mini flow engine

**Section home:** code under `src/sequence_extensions/flow/`; tests under `tests/`.

The audit-first engine built directly on the [futures library](../futures/README.md):
`@node` wraps a function with policy, `execute_flow` opens a run, and futures
passed as arguments become dependency edges. Code lives in
[`src/sequence_extensions/flow/`](src/sequence_extensions/flow/).

## Public names

- `@node` — retry, backoff, timeout policy around a function, plus `.submit()`.
- `execute_flow` — open a top-level run and return a `Run`.
- `gather` — one future for a value with every future replaced by its result.
- `Run` — one run's result, identity, status, log, duration, and error.
- `RunOptions` — per-run pool, log, retry, timeout, and node-default options.
- `NodePolicy` — the per-run default policy for nodes that left values unset.
- The plan document (`flow-plan/2`) and the JSON-lines run log — emitted and
  decoded by `plan_document`, `execute_plan`, and `RunLog`.

## Where to look

- Semantics, run options, the plan document, and per-symbol contracts: [reference](docs/reference.md).
- Runnable tours: [`examples/README.md`](examples/README.md) — `campaign.py`,
  `policies.py`, `run_log.py`, `process_pool.py`, and `plan_workflow/`.
- Current-state engine design: [flow engine — one node primitive](/packages/flow/docs/breakdown/02-architecture/flow-engine-decorators-over-the-graph-substrate.md).
- Tests: [`tests/`](tests/).

## Boundaries

The run log is the executed truth of a run; re-running is a fresh run. The
engine adds no third-party runtime dependency and imports and declares only the
futures library. What crosses the engine's library border is the published
`flow-plan/2` schema and the public symbols; the layer order and the one-way
rule live in the [architecture document](/docs/architecture.md).

## Breakdown

The package breakdown is authoritative for flow: [package breakdown](/packages/flow/docs/breakdown/README.md).
Cross-package facts live in [Architecture](/docs/architecture.md).
