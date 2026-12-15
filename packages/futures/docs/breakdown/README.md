# futures — package breakdown

## Purpose and scope

This folder is the authoritative current-state record for the `futures`
distribution: a reader uses it to decide what the futures library — the awkward
parts of `concurrent.futures` made usable — guarantees and where its interface
ends, and without it those package facts drift back into a cross-package
document.

`GraphFuture` nodes form a DAG and `GraphPool` executes them on a bounded thread
pool; `ProcessFuture` runs one bounded attempt in a child process. The library
wraps the awkward parts of `concurrent.futures`, so it is the engine's substrate
and a product of its own. The distribution has zero runtime dependencies, and
the package imports and declares no sibling; the layer order and the one-way
rule live in the [architecture document](/docs/architecture.md)
([futures `__init__.py:1`](/packages/futures/src/sequence_extensions/futures/__init__.py)).

## Public interface

The package is imported as `sequence_extensions.futures`. The `sequence_extensions`
import root re-exports `GraphFuture`, `GraphPool`, `ProcessFuture`, and the
`graph_future` module; `is_dependency`, `iter_postorder`, and
`dependency_graph` stay on the package path (`sequence_extensions.futures`).

| Public name | Implementation | Role |
| --- | --- | --- |
| `GraphFuture` | `_node.py` | One DAG node; runs after its dependencies resolve |
| `GraphPool` | `_pool.py` | Drives binding and evaluation on a bounded thread pool |
| `ProcessFuture` | `process_future.py` | One bounded attempt in a child process, with timeout, retries, and cancel/kill |
| `is_dependency` | `_node.py` | Reports whether a value is a future dependency |
| `iter_postorder` | `_traversal.py` | Deterministic leaves-first walk with cycle detection |
| `dependency_graph` | `_traversal.py` | Maps each reachable node to its direct graph dependencies |
| `graph_future` | `graph_future.py` | Re-export facade carrying all eleven public names |

The public surface is owned by
[Futures public interface](02-architecture/public-interface.md); per-method
signatures, parameters, returns, and raises are owned by
[`reference.md`](../reference.md). This breakdown does not duplicate them.

## Architecture

`graph_future.py` is the public module path; the implementation lives in private modules beside it: `_node.py`, `_pool.py`, `_traversal.py`, `_settlement.py`, and `_errors.py`. `process_future.py` is the second public module path.
The library supplies dependency ordering, event-driven scheduling on a bounded
thread pool, a bounded attempt in a child process, result forwarding, and cycle
detection; the extension seams let a caller change dispatch or failure
settlement without touching library internals.
The two architecture leaves own the detail:
[Futures library mechanics](02-architecture/graph-substrate.md) covers
scheduling, lifetime, bind versus result, cancellation, ownership, chaining,
cycle detection, and the extension seams;
[Futures public interface](02-architecture/public-interface.md)
covers the stable names, import paths, and error contracts. This README does not
repeat either.

## Implementation

The source is `/packages/futures/src/sequence_extensions/futures/`. The distribution
is `sequence-extensions-futures`, version 3.4.0, with `dependencies = []` and
Python `>=3.11` ([`pyproject.toml:6`](/packages/futures/pyproject.toml)).

## Verification

The suite is `/packages/futures/tests/`: `test_graph_future.py` covers the
dependency-graph facet and `test_examples.py` runs the tour. Run it from the
repository root with `pytest packages/futures/tests`. The section policy assigns
these tests the `level_component` marker
([`markers.py:24`](/markers.py)), and
`test_graph_future.py` imports the names from the `sequence_extensions` import
root, so a passing run also proves that re-export
([`test_graph_future.py:10`](/packages/futures/tests/test_graph_future.py)).

## Operation

Install the distribution directly:

```bash
pip install sequence-extensions-futures
```

Imported on its own, the package is reachable at `sequence_extensions.futures`;
the `sequence_extensions` import root also exports the same names there.
Runnable usage is the [futures tour](/packages/futures/examples/README.md); this
package does not carry an inline example.

## Layers

- [Intent](00-intent/README.md) — why the futures library exists and what it refuses.
- [Product](01-product/README.md) — the capabilities a caller relies on.
- [Architecture](02-architecture/README.md) — library mechanics and the public
  surface, split into [Futures library mechanics](02-architecture/graph-substrate.md) and
  [Futures public interface](02-architecture/public-interface.md).
- [API reference](../reference.md) — per-method signatures, parameters, returns,
  and raises.
- [`INDEX.md`](INDEX.md) — generated navigation for this folder.
