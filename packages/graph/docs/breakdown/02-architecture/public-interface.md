---
id: INFO-053
type: info
title: Graph public interface
summary: The stable graph surface is GraphFuture, GraphPool, is_dependency, iter_postorder, and the graph_future module; the umbrella re-exports three names and the extension seams stay internal
date: 2026-12-10
status: current
---

# Graph public interface

## Purpose

The downstream integrator choosing a graph import uses this node to know which names are stable API and which are extension seams; without it, private hooks read as supported surface.

---

The graph distribution exposes four names and one module. `package` below means `sequence_extensions.graph`; `umbrella` means the `sequence_extensions` root. Nothing else in the package is public, including the leading-underscore scheduling methods and the two extension seams. Per-method signatures, parameters, returns, and raises are owned by `packages/graph/docs/reference.md`; the mechanics behind them are owned by (Graph substrate) `INFO-052`.

| Public name | Import paths | Role |
| --- | --- | --- |
| `GraphFuture` | package, umbrella | One DAG node |
| `GraphPool` | package, umbrella | Bounded graph evaluator |
| `is_dependency` | package only | Dependency predicate |
| `iter_postorder` | package only | Leaves-first dependency walk |
| `graph_future` | umbrella, package | Module carrying all four names |

`sequence_extensions.graph.graph_future` is also a direct module path. The umbrella re-exports `GraphFuture`, `GraphPool`, and `graph_future`; it does not re-export `is_dependency` or `iter_postorder` (`packages/umbrella/src/sequence_extensions/__init__.py:18`).

Stable error contracts:

| Situation | Error |
| --- | --- |
| No function supplied | `TypeError` |
| Unbound node read | `RuntimeError` |
| Result wait expires | `TimeoutError` |
| Cancelled node read | `concurrent.futures.CancelledError` |
| Cyclic graph | `ValueError("dependency cycle detected")` |
| Node bound to another pool | `ValueError` |
| Invalid `max_workers` | `ValueError` |
| Pool entered twice | `RuntimeError` |
| Node function raises | its exception propagates |

A `SystemExit` or `KeyboardInterrupt` from a node body arrives wrapped in `RuntimeError`. The reference lists these raises per method, including the exact messages where a message is part of the contract.

`set_exception_if_pending` and `_submit_node` are extension contracts, not public API. A subclass may override them to change failure settlement or dispatch, as the flow plan and process pools do; callers must not depend on them. Everything else named with a leading underscore is internal.
