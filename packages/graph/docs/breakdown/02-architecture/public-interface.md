---
id: INFO-053
type: info
title: Graph public interface
summary: The stable graph surface is GraphFuture, GraphPool, CycleError, AlreadyBoundError, UnboundNodeError, is_dependency, iter_postorder, dependency_graph, normalise_exception, settle_exception, and the graph_future module; the umbrella re-exports three names and the dispatch seam is a supported subclass contract
date: 2026-12-14
status: current
---

# Graph public interface

## Purpose

The downstream integrator choosing a graph import uses this node to know which names are stable API and which are extension seams; without it, private hooks read as supported surface.

---

The graph distribution exposes ten names and one module. The implementation behind that module is split into private submodules, so the module path and the ten names are the whole public surface. `package` below means `sequence_extensions.graph`; `umbrella` means the `sequence_extensions` root. Nothing else in the package is public, including the leading-underscore scheduling methods; the four dispatch hooks are a supported subclass contract described below. Per-method signatures, parameters, returns, and raises are owned by `packages/graph/docs/reference.md`; the mechanics behind them are owned by (Graph substrate) `INFO-052`.

| Public name | Import paths | Role |
| --- | --- | --- |
| `GraphFuture` | package, umbrella | One DAG node |
| `GraphPool` | package, umbrella | Bounded graph evaluator |
| `CycleError` | package only | Cyclic declared graph (`ValueError` subclass) |
| `AlreadyBoundError` | package only | Node owned by another pool (`ValueError` subclass) |
| `UnboundNodeError` | package only | Node result read before a bind (`RuntimeError` subclass) |
| `is_dependency` | package only | Dependency predicate |
| `iter_postorder` | package only | Leaves-first dependency walk |
| `dependency_graph` | package only | Map each reachable node to its direct graph dependencies |
| `normalise_exception` | package only | Wrap a `BaseException` as an ordinary exception |
| `settle_exception` | package only | Settle a future unless done, swallowing the cancellation race |
| `graph_future` | umbrella, package | Re-export facade carrying all ten names |

`sequence_extensions.graph.graph_future` is also a direct module path. The umbrella re-exports `GraphFuture`, `GraphPool`, and `graph_future`; it does not re-export the error types, `is_dependency`, `iter_postorder`, `dependency_graph`, `normalise_exception`, or `settle_exception` (`packages/umbrella/src/sequence_extensions/__init__.py:18`).

Stable error contracts:

| Situation | Error |
| --- | --- |
| No function supplied | `TypeError` |
| Unbound node read | `UnboundNodeError` (a `RuntimeError`) |
| Result wait expires | `TimeoutError` |
| Cancelled node read | `concurrent.futures.CancelledError` |
| Dependency failed or cancelled | dependent is cancelled; its read raises `concurrent.futures.CancelledError` |
| Cyclic graph | `CycleError("dependency cycle detected")` (a `ValueError`) |
| Node bound to another pool | `AlreadyBoundError` (a `ValueError`) |
| Invalid `max_workers` | `ValueError` |
| Pool entered twice | `RuntimeError` |
| Node function raises | its exception propagates |

A `SystemExit` or `KeyboardInterrupt` from a node body arrives wrapped in `RuntimeError`. The reference lists these raises per method, including the exact messages where a message is part of the contract.

`_submit_node`, `_ensure_executor`, `_dispatch`, and `_resolve_arguments` are a supported subclass contract, not public names. `_submit_node` is the base method that locks, handles shutdown-cancel, calls `_ensure_executor`, then `_dispatch`. A subclass overrides `_ensure_executor` (create the executor in `self._executor`) and `_dispatch` (hand a ready node to it, settling `node.future` exactly once and not raising) to change dispatch without touching graph internals; the pool settles a dispatch failure with `settle_exception`. These four names are stable across minor releases and covered by the contract tests. Everything else named with a leading underscore is internal and may change.
