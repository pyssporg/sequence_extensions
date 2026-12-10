# graph — package breakdown

## Purpose and scope

This folder is the authoritative current-state record for the `graph`
distribution: a reader uses it to decide what the dependency-graph substrate
guarantees and where its interface ends, and without it those package facts
drift back into the umbrella product breakdown.

`GraphFuture` nodes form a DAG and `GraphPool` executes them on a bounded thread
pool. This is the execution substrate, not the flow product. The distribution
has zero runtime dependencies, and the dependency direction is one way: the flow
layer imports and subclasses this substrate, while `graph` never imports
`sequence_extensions.flow`
([graph `__init__.py:1`](/packages/graph/src/sequence_extensions/graph/__init__.py),
[`process_pool.py:36`](/packages/flow/src/sequence_extensions/flow/_execution/process_pool.py)).

## Public interface

The package is imported as `sequence_extensions.graph`. The umbrella facade
re-exports `GraphFuture`, `GraphPool`, and the `graph_future` module from
`sequence_extensions`; `is_dependency` and `iter_postorder` stay on the package
path (`sequence_extensions.graph`).

| Public name | Module | Role |
| --- | --- | --- |
| `GraphFuture` | `graph_future.py` | One DAG node; runs after its dependencies resolve |
| `GraphPool` | `graph_future.py` | Drives binding and evaluation on a bounded thread pool |
| `is_dependency` | `graph_future.py` | Reports whether a value is a graph dependency |
| `iter_postorder` | `graph_future.py` | Deterministic leaves-first walk with cycle detection |
| `graph_future` | `graph_future.py` | Module that carries all four public names |

The public surface is owned by
[Graph public interface](02-architecture/public-interface.md); per-method
signatures, parameters, returns, and raises are owned by
[`reference.md`](../reference.md). This breakdown does not duplicate them.

## Architecture

`graph_future.py` is the whole implementation: one module, no internal package.
The substrate supplies dependency ordering, event-driven scheduling on a bounded
thread pool, result forwarding, and cycle detection; the flow layer imports and
subclasses it. The two architecture leaves own the detail:
[Graph substrate](02-architecture/graph-substrate.md) covers scheduling,
lifetime, bind versus result, cancellation, ownership, chaining, cycle
detection, and the extension seams; [Graph public interface](02-architecture/public-interface.md)
covers the stable names, import paths, and error contracts. This README does not
repeat either.

## Implementation

The source is `/packages/graph/src/sequence_extensions/graph/`. The distribution
is `sequence-extensions-graph`, version 3.2.0, with `dependencies = []` and
Python `>=3.11` ([`pyproject.toml:6`](/packages/graph/pyproject.toml)).

## Verification

The suite is `/packages/graph/tests/`: `test_graph_future.py` covers the
substrate and `test_examples.py` runs the tour. Run it from the repository root
with `pytest packages/graph/tests`. The section policy assigns these tests the
`level_component` marker ([`markers.py:24`](/markers.py)), and
`test_graph_future.py` imports the names from the umbrella root, so a passing
run also proves the `sequence_extensions` re-export
([`test_graph_future.py:10`](/packages/graph/tests/test_graph_future.py)).

## Operation

Install the distribution directly, or install the umbrella that carries it:

```bash
pip install sequence-extensions-graph
pip install sequence-extensions-flow
```

With only the graph distribution installed, import from
`sequence_extensions.graph` instead of the umbrella root. Runnable usage is the
[graph tour](/packages/graph/examples/README.md); this package does not carry an
inline example.

## Layers

- [Intent](00-intent/README.md) — why the substrate exists and what it refuses.
- [Product](01-product/README.md) — the capabilities a caller relies on.
- [Architecture](02-architecture/README.md) — substrate mechanics and the public
  surface, split into [Graph substrate](02-architecture/graph-substrate.md) and
  [Graph public interface](02-architecture/public-interface.md).
- [API reference](../reference.md) — per-method signatures, parameters, returns,
  and raises.
- [`INDEX.md`](INDEX.md) — generated navigation for this folder.
