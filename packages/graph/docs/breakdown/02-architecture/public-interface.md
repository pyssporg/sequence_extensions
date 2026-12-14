---
id: INFO-053
type: info
title: Graph public interface
summary: The stable graph surface is GraphFuture, GraphPool, is_dependency, iter_postorder, normalise_exception, settle_exception, and the graph_future module; the umbrella re-exports three names and the extension seams stay internal
date: 2026-12-10
status: current
---

# Graph public interface

## Purpose

The downstream integrator choosing a graph import uses this node to know which names are stable API and which are extension seams; without it, private hooks read as supported surface.

---

The graph distribution exposes six names and one module. `package` below means `sequence_extensions.graph`; `umbrella` means the `sequence_extensions` root. Nothing else in the package is public, including the leading-underscore scheduling methods and the extension seams (`_submit_node`, `_ensure_executor`, `_dispatch`, `set_exception_if_pending`). Per-method signatures, parameters, returns, and raises are owned by `packages/graph/docs/reference.md`; the mechanics behind them are owned by (Graph substrate) `INFO-052`.

| Public name | Import paths | Role |
| --- | --- | --- |
| `GraphFuture` | package, umbrella | One DAG node |
| `GraphPool` | package, umbrella | Bounded graph evaluator |
| `is_dependency` | package only | Dependency predicate |
| `iter_postorder` | package only | Leaves-first dependency walk |
| `normalise_exception` | package only | Wrap a `BaseException` as an ordinary exception |
| `settle_exception` | package only | Settle a future unless done, swallowing the cancellation race |
| `graph_future` | umbrella, package | Module carrying all six names |

`sequence_extensions.graph.graph_future` is also a direct module path. The umbrella re-exports `GraphFuture`, `GraphPool`, and `graph_future`; it does not re-export `is_dependency`, `iter_postorder`, `normalise_exception`, or `settle_exception` (`packages/umbrella/src/sequence_extensions/__init__.py:18`).

Stable error contracts:

| Situation | Error |
| --- | --- |
| No function supplied | `TypeError` |
| Unbound node read | `RuntimeError` |
| Result wait expires | `TimeoutError` |
| Cancelled node read | `concurrent.futures.CancelledError` |
| Dependency failed or cancelled | dependent is cancelled; its read raises `concurrent.futures.CancelledError` |
| Cyclic graph | `ValueError("dependency cycle detected")` |
| Node bound to another pool | `ValueError` |
| Invalid `max_workers` | `ValueError` |
| Pool entered twice | `RuntimeError` |
| Node function raises | its exception propagates |

A `SystemExit` or `KeyboardInterrupt` from a node body arrives wrapped in `RuntimeError`. The reference lists these raises per method, including the exact messages where a message is part of the contract.

`_submit_node`, `_ensure_executor`, `_dispatch`, `set_exception_if_pending`, and `resolve_arguments` are extension contracts, not public API. `_submit_node` is the base method that locks, handles shutdown-cancel, calls `_ensure_executor`, then `_dispatch`. A subclass overrides `_ensure_executor` (create the executor in `self._executor`) and `_dispatch` (hand a ready node to it, settling `node.future` exactly once and not raising) to change dispatch without touching graph internals; `set_exception_if_pending` delegates to `settle_exception`. Callers must not depend on these hooks. Everything else named with a leading underscore is internal.
