# futures — the futures library

**Section home:** code under `src/sequence_extensions/futures/`; tests under `tests/`.

The futures library wraps the awkward parts of `concurrent.futures`: a future
can be an argument to another future, a bounded attempt runs in a child process
that can be stopped, and the waiting, composition, collecting, and settling
mechanics arrive ready-made. The dependency-graph future and its pool are one
facet: `GraphFuture` nodes form a DAG, and `GraphPool` runs them on a bounded
thread pool once their dependencies complete. It supports dependency-ordered
evaluation, exact node results, recursive pool resolution of returned work,
bounded result inspection, failure handling and dependent cancellation,
graph-shape viewing as text or plain data, step lifecycle observation, per-step
attempt bounds, named argument override and reset, and selective re-evaluation of only the
changed step and its dependents on the next evaluation. Code
lives in [`src/sequence_extensions/futures/`](src/sequence_extensions/futures/);
the package root re-exports seven names: `AttemptPolicy`, `CycleError`, `Edge`,
`GraphFuture`, `GraphPool`, `GraphShape`, and `snapshot`; `GraphFuture` also
carries the graph helpers as static methods (`is_dependency`, `iter_postorder`,
`dependency_graph`, `validate`) and the
`override`/`reset_override`/`graph`/`execute`/`settle_result`/`settle_exception`/
`cancellation_cause` methods, and the settlement helpers live on the `mechanics`
module path.

## Public names

- `GraphFuture` — one node in the DAG; its function runs after its inputs; its own result is exactly what the body returned, including a returned future, and inline `run`/`execute`/`result` do not resolve or schedule it. `run()` executes the body fresh on every call and never reuses a cached outcome; read `result()` to reuse the stored outcome. `override(**named)` changes stored arguments or default variables and bumps the revision, `reset_override(name)` restores one baseline, and the next evaluation re-runs only the affected path. Changes are independent of pools and allowed during a running evaluation. `execute` is the public inline execution seam, `settle_result`/`settle_exception` settle once with an optional epoch, and `cancellation_cause()` reports the failed dependency behind a cancellation.
- `GraphPool` — bounded graph evaluator; `result` waits for the pool-resolved final value, and `submit` starts or joins evaluation and returns a pool-resolved outcome future (recursively resolving returned `GraphFuture`/plain `Future` chains at the root and in dependency values, distinct from the node's raw future). Nodes are not claimed or owned.
- `AttemptPolicy` — a frozen value object bundling a node's attempt options (`timeout`/`retries`/`retry_delay`/`on_attempt`).
- `CycleError` — a declared graph loops back on itself, or returned work forms a cycle during pool resolution.
- `Edge` — one declared or returned edge in a graph-shape snapshot.
- `GraphShape` — a read-only graph snapshot with `render()` text and `to_dict()` data views.
- `snapshot` — alias of `GraphShape.snapshot(roots)`.

The package root carries seven names. `node`, `policy`, `pool`, `mechanics`, and
`shape` are the module paths for the three objects (`GraphFuture`,
`AttemptPolicy`, `GraphPool`), the generic future helpers and settlement rule,
and the read-only shape snapshot. The shape names `Edge`, `GraphShape`, and
`snapshot` are exported from `shape` and re-exported by the package root; the
umbrella re-exports only `GraphFuture`, `GraphPool`, and `AttemptPolicy`. The
graph helpers are static methods on `GraphFuture` (`is_dependency`,
`iter_postorder`, `dependency_graph`, `validate`), and `GraphFuture.graph()`
returns the shape's deterministic ASCII render. The settlement helpers — wrapping a
`BaseException` as an ordinary `Exception`, and settling any
`concurrent.futures.Future` at most once with the cancellation race swallowed —
live on the `mechanics` module path, not the facade.
A node built with `process=True` runs each attempt in a fresh child process — the private process attempt engine — with a timeout that stops it, retries, and cancel/kill.

## Where to look

- Public interface and architecture: the
  [futures package breakdown](docs/breakdown/README.md), with the
  [public interface](docs/breakdown/02-architecture/public-interface.md) and the
  [mechanics](docs/breakdown/02-architecture/graph-substrate.md) as its leaves.
- Per-method signatures, parameters, returns, and raised errors:
  [reference](docs/reference.md).
- Runnable tour: [`examples/`](examples/README.md) — the
  [`cli.py`](examples/cli.py) runner and the small example functions in
  [`graph_futures.py`](examples/graph_futures.py),
  [`attempts.py`](examples/attempts.py), and
  [`mechanics.py`](examples/mechanics.py).
- Tests: [`tests/`](tests/).

## Boundaries

This package is the engine's substrate and a product of its own. It makes
futures usable: dependency ordering, a bounded attempt in a child process,
exact node results with recursive pool resolution of returned work, cycle
detection, settling, graph-shape inspection, named input override and reset,
and selective re-evaluation of only the changed step and its
dependents, over ordinary functions. It
imports and declares no sibling, and it keeps no run record. The layer order and
the one-way rule live in the [architecture document](/docs/architecture.md); the
mechanics in the [futures library internals](docs/breakdown/02-architecture/graph-substrate.md).

## Breakdown

- [Futures package breakdown](/packages/futures/docs/breakdown/README.md) — authoritative for this package's scope, interface, architecture, implementation, verification, and operation.
- [Umbrella product breakdown](/packages/umbrella/docs/breakdown/README.md) — cross-package facts for the six distributions.
