# graph — dependency-graph futures

**Section home:** code under `src/sequence_extensions/graph/`; tests under `tests/`.

The execution substrate: `GraphFuture` nodes form a DAG, and `GraphPool` runs
them on a bounded thread pool once their dependencies complete. Code lives in
[`src/sequence_extensions/graph/`](src/sequence_extensions/graph/);
`GraphFuture` and `GraphPool` are re-exported from the package root, and the
module path also exposes `is_dependency`, `iter_postorder`, and
`dependency_graph`; `GraphFuture` carries the same three as `staticmethod`
aliases.

## Public names

- `GraphFuture` — one node in the DAG; its function runs after its inputs.
- `GraphPool` — drives scheduling and evaluation of a graph.
- `is_dependency` — report whether a value is a graph dependency.
- `iter_postorder` — the deterministic leaves-first dependency walk.
- `dependency_graph` — map each reachable node to its direct graph dependencies.
- `normalise_exception` — wrap a `BaseException` as an ordinary `Exception` for a future boundary.
- `settle_exception` — settle any `concurrent.futures.Future` once, swallowing the cancellation race.

The full surface is ten names; the error types are listed in the
[public interface](docs/breakdown/02-architecture/public-interface.md).

## Where to look

- Public interface and architecture: the
  [graph package breakdown](docs/breakdown/README.md), with the
  [public interface](docs/breakdown/02-architecture/public-interface.md) and the
  [substrate](docs/breakdown/02-architecture/graph-substrate.md) as its leaves.
- Per-method signatures, parameters, returns, and raised errors:
  [reference](docs/reference.md).
- Runnable tour: [`examples/graph_futures.py`](examples/graph_futures.py) and its
  [`examples/README.md`](examples/README.md).
- Tests: [`tests/`](tests/).

## Boundaries

This package is the substrate, not a product of its own. It supplies
dependency ordering, bounded scheduling, result forwarding, and cycle detection
over ordinary functions, and it imports and declares no sibling. The layer order
and the one-way rule live in the [architecture document](/docs/architecture.md);
the mechanics in the [graph substrate](docs/breakdown/02-architecture/graph-substrate.md).

## Breakdown

- [Graph package breakdown](/packages/graph/docs/breakdown/README.md) — authoritative for this package's scope, interface, architecture, implementation, verification, and operation.
- [Umbrella product breakdown](/packages/umbrella/docs/breakdown/README.md) — cross-package facts for the six distributions.
