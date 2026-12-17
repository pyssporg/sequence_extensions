# futures — the futures library

**Section home:** code under `src/sequence_extensions/futures/`; tests under `tests/`.

The futures library wraps the awkward parts of `concurrent.futures`: a future
can be an argument to another future, a bounded attempt runs in a child process
that can be stopped, and the waiting, chaining, collecting, and settling
mechanics arrive ready-made. The dependency-graph future and its pool are one
facet: `GraphFuture` nodes form a DAG, and `GraphPool` runs them on a bounded
thread pool once their dependencies complete. Code lives in
[`src/sequence_extensions/futures/`](src/sequence_extensions/futures/);
`GraphFuture`, `GraphPool`, and `AttemptPolicy` are re-exported from the package
root, and the module path also exposes `is_dependency`, `iter_postorder`, and
`dependency_graph`; `GraphFuture` carries the same three as `staticmethod`
aliases.

## Public names

- `GraphFuture` — one node in the DAG; its function runs after its inputs.
- `GraphPool` — drives scheduling and evaluation of a graph.
- `AttemptPolicy` — a frozen value object bundling a node's attempt options (`timeout`/`retries`/`retry_delay`/`on_attempt`).
- `CycleError` — a declared graph loops back on itself.
- `AlreadyBoundError` — a node is already owned by another pool.
- `UnboundNodeError` — a node result is read before any pool binds it.
- `is_dependency` — report whether a value is a future dependency.
- `iter_postorder` — the deterministic leaves-first dependency walk.
- `dependency_graph` — map each reachable node to its direct graph dependencies.
- `normalise_exception` — wrap a `BaseException` as an ordinary `Exception` for a future boundary.
- `settle_exception` — settle any `concurrent.futures.Future` once, swallowing the cancellation race.

The full surface is twelve names: `graph_future` is the facade carrying all of
them. A node built with `process=True` runs each attempt in a fresh child process — the private process attempt engine — with a timeout that stops it, retries, and cancel/kill.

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
result forwarding, cycle detection, and settling, over ordinary functions. It
imports and declares no sibling, and it keeps no run record. The layer order and
the one-way rule live in the [architecture document](/docs/architecture.md); the
mechanics in the [futures library internals](docs/breakdown/02-architecture/graph-substrate.md).

## Breakdown

- [Futures package breakdown](/packages/futures/docs/breakdown/README.md) — authoritative for this package's scope, interface, architecture, implementation, verification, and operation.
- [Umbrella product breakdown](/packages/umbrella/docs/breakdown/README.md) — cross-package facts for the six distributions.
