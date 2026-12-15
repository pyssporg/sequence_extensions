---
id: INFO-053
type: info
title: Graph public interface
summary: The stable graph surface is ten names — GraphFuture, GraphPool, CycleError, AlreadyBoundError, UnboundNodeError, is_dependency, iter_postorder, dependency_graph, normalise_exception, settle_exception — plus the graph_future facade and the process_future helper module; the umbrella re-exports three names and the dispatch seam is a five-hook supported subclass contract
date: 2026-12-14
status: current
---

# Graph public interface

## Purpose

The downstream integrator choosing a graph import uses this node to know which names are stable API and which are extension seams; without it, private hooks read as supported surface.

---

The graph distribution exposes ten names and two module paths. `graph_future` is the facade carrying all ten; `process_future` is a separate helper module that neither the facade nor the umbrella re-exports. The implementation behind the facade is split into private submodules, so the module paths and the ten names are the whole public surface. `package` below means `sequence_extensions.graph`; `umbrella` means the `sequence_extensions` root. Nothing else in the package is public, including the leading-underscore scheduling methods; the five subclass hooks are a supported subclass contract described below. Per-method signatures, parameters, returns, and raises are owned by `packages/graph/docs/reference.md`; the mechanics behind them are owned by (Graph substrate) `INFO-052`.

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
| `normalise_exception` | package only | Normalise a `BaseException` to an ordinary `Exception` so it can cross a future boundary |
| `settle_exception` | package only | Settle a `concurrent.futures.Future` once, swallowing the cancellation race |
| `graph_future` | umbrella, package | Re-export facade carrying all ten names |
| `process_future` | package only | Process-backed future: one child per attempt, with timeout, retries, and cancel/kill |

The two value-level helpers stay public on purpose. Together they encode one product rule: a `BaseException` raised by a node body must never cross a future boundary, and a future must be settled at most once with the cancellation race swallowed. Two callers need that rule — the graph worker and the flow attempt loop — and the attempt loop cannot reuse the graph settlement there because it adds retries, timeouts, and run-log writes. The rule therefore lives in the lower layer and is public: its only parameters are a `concurrent.futures.Future` and an exception, and the vision admits a standard artifact at a border (`packages/umbrella/docs/breakdown/00-intent/vision.md:47`). Re-implementing it in the child was the wrong split; that is why it is documented as public rather than as a convenience. Both stay module-level only, with no class aliases, because their receiver is a `concurrent.futures.Future`, not a graph object.

`GraphFuture` carries three `staticmethod` aliases of the module-level functions — `GraphFuture.is_dependency`, `GraphFuture.iter_postorder`, and `GraphFuture.dependency_graph` — so a caller who imports only `GraphFuture` and `GraphPool` reaches the common call surface. The module-level names are canonical and are what `flow` imports.

`sequence_extensions.graph.graph_future` is also a direct module path. The umbrella re-exports `GraphFuture`, `GraphPool`, and `graph_future`; it does not re-export the error types, `is_dependency`, `iter_postorder`, `dependency_graph`, `normalise_exception`, or `settle_exception` (`packages/umbrella/src/sequence_extensions/__init__.py:18`).

`sequence_extensions.graph.process_future` is the second module path. `ProcessFuture` runs one callable in a fresh `spawn` child and exposes it as a real `concurrent.futures.Future`, with a per-attempt `timeout` that kills the child, `retries` with `retry_delay`, and `cancel()`/`kill()` that stop work already started; one child per attempt is what makes those guards real, because a thread cannot be preempted and a `ProcessPoolExecutor` worker cannot be killed on its own. It is a graph-package helper on purpose: it sits beside `GraphFuture` and `GraphPool` for graph work that needs process isolation, and it does not justify a seventh distribution for one module. Its only package import is the settlement rule it shares with the graph worker, and it imports nothing from `flow`, so run policy, the run log, and audit stay in the flow layer, and either layer can adopt it without inverting an edge.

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

`_submit_node`, `_ensure_executor`, `_dispatch`, `_resolve_arguments`, and `_settle` are a supported subclass contract, not public names. `_submit_node` is the base method that locks, handles shutdown-cancel, calls `_ensure_executor`, then `_dispatch`. A subclass overrides `_ensure_executor` (create the executor in `self._executor`) and `_dispatch` (hand a ready node to it, settling `node.future` exactly once and not raising) to change dispatch without touching graph internals; the pool settles a dispatch failure with `node._settle(exc)`. These five names are stable across minor releases and covered by the contract tests. Everything else named with a leading underscore is internal and may change.
