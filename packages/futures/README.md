# futures — the futures library

**Section home:** code under `src/sequence_extensions/futures/`; tests under `tests/`.

`sequence_extensions.futures` provides three public surfaces for ordinary Python
functions:

- **future surface** — `RecursiveFuture`: one step's definition, inputs,
  attempts, hooks, direct run, raw outcome, cancellation, and state clearing.
- **graph surface** — `RecursiveGraph`: read-only dependency traversal, shape,
  validation, and failure-origin diagnosis.
- **pool surface** — `RecursivePool` and `Evaluation`: bounded dependency-order
  evaluation, returned-work resolution, reuse/rerun, failure propagation, and
  evaluation cancellation.

Public modules are `recursive_future.py`, `recursive_graph.py`, and
`recursive_pool.py`. The old `node`, `pool`, `policy`, `shape`, and `mechanics`
paths are gone; no compatibility layer remains.

## Public names

- `RecursiveFuture` — one step; exact raw result; no implicit scheduling or
  returned-work resolution; fails fast on non-value future inputs in direct run.
- `RecursiveGraph`, `GraphShape`, `Edge`, `FailureOrigin`, `snapshot` — read-only
  graph views and failure-origin diagnosis. `iter_postorder`, `dependency_graph`,
  and `validate` are public helpers with caller-supplied dependency lookup.
- `RecursivePool`, `Evaluation` — bounded evaluation with `submit`/`result`,
  selective reuse, one-time `force`, returned-work resolution, and isolated
  cancellation.
- `AttemptPolicy`, `CycleError`, `BusyStepError`, `UnavailableInputError` —
  configuration and public errors.

The umbrella root re-exports `RecursiveFuture`, `RecursivePool`, and
`AttemptPolicy`. Zero runtime dependencies; Python >= 3.11.

## Where to look

- API reference: [reference](docs/reference.md).
- Working tracker: [architecture-overhaul-tracker](docs/architecture-overhaul-tracker.md).
- Runnable examples: [`examples/`](examples/README.md) —
  `graph_futures.py`, `attempts.py`, and `cli.py`.
- Tests: [`tests/`](tests/).
- Breakdown: [futures package breakdown](docs/breakdown/README.md).

## Boundaries

The package imports and declares no sibling distribution and keeps no run log.
`flow` is the only runtime consumer and uses the three public surfaces only.
