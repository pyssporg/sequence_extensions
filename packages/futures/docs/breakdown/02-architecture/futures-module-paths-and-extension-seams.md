---
id: INFO-055
type: info
title: Futures module paths and extension seams
summary: The graph_future, mechanics, and shape module paths, umbrella re-exports for the facade, and the supported five-hook subclass contract
date: 2026-12-17
status: current
---

# Futures module paths and extension seams

## Purpose

The engineer extending dispatch or choosing a module path on the futures package uses this node for module-path facts, umbrella re-exports, and the supported subclass hooks; without it, internal submodules or private methods look public.

---

`sequence_extensions.futures.graph_future` is also a direct module path. The umbrella re-exports `GraphFuture`, `GraphPool`, `AttemptPolicy`, and `graph_future`; it does not re-export the error types, `is_dependency`, `iter_postorder`, `dependency_graph`, `normalise_exception`, or `settle_exception` (`packages/umbrella/src/sequence_extensions/__init__.py:19`).

The child-process attempt engine is deliberately not a module path. `GraphFuture(process=True)` runs each attempt in a fresh `spawn` child — one child per attempt — with a per-attempt `timeout` that kills the child, `retries` with `retry_delay`, per-attempt `on_attempt` reporting, and `cancel()`/`kill()` that stop work already started; one child per attempt is what makes those guards real, because a thread cannot be preempted and a `ProcessPoolExecutor` worker cannot be killed on its own. The engine lives in the private `_internal` subpackage as `_internal.process`, shares the exactly-once attempt bookkeeping (`_internal.attempt`) with the thread path, and is not importable surface: the one front is `GraphFuture`. Its only package import is the settlement rule it shares with the graph worker, and it imports nothing from `flow`, so run policy, the run log, and audit stay in the flow layer, and either layer can adopt the engine without inverting an edge.

`sequence_extensions.futures.mechanics` is the second module path. It holds the generic mechanics of working with a `concurrent.futures.Future` — `ErrorValue`, `TimedRun`, `run_with_timeout`, `errors_as_values`, `settle_result`, `forward_settlement`, `cancel_pending`, `resolve_containers`, and `wait_all_ignoring_errors` — with no policy, run log, or run identity, so a caller can use the library on its own and not only through the engine. The nine names are module-level only and exported from `mechanics.__all__`: the module is not in the facade `__all__`, the package root, or the umbrella. `errors_as_values` converts a raised `Exception` into a returned value (`on_error(exc)` or a frozen picklable `ErrorValue`) while a `BaseException` that is not an `Exception` still propagates. It reuses `settle_exception` rather than re-exporting it, and its only package import is that rule, so either layer can adopt it without inverting an edge. Adopting it inside `flow`, replacing the hand-rolled copies, is a separate decision and not part of this surface.

`sequence_extensions.futures.shape` is the third module path. It holds a read-only `GraphShape` snapshot over a graph — `roots`, `nodes` in post-order, `edges` of kind `declared` or `returned`, and a reversed `dependents` map — so a caller can inspect the DAG without executing it. A `declared` edge is an argument dependency (read-only after bind); a `returned` edge is recorded when a node body returns another `GraphFuture`, so it is invisible to a snapshot taken before that node runs. Plain `concurrent.futures.Future` values never appear, matching `dependency_graph`. The three names (`Edge`, `GraphShape`, `snapshot`) are module-level only and exported from `shape.__all__`: the module is not in the facade `__all__`, the package root, or the umbrella, and it imports nothing from `flow`.

`schedule_node`, `ensure_executor`, `submit_to_executor`, `resolve_arguments`, and `settle_exception` are a supported subclass contract, not public names. `schedule_node` is the base method that locks, handles shutdown-cancel, calls `ensure_executor`, then `submit_to_executor`. A subclass overrides `ensure_executor` (create the executor in `self._executor`) and `submit_to_executor` (hand a ready node to it, settling `node.future` exactly once and not raising) to change dispatch without touching library internals; the pool settles a dispatch failure with `node.settle_exception(exc)`. These five names are stable across minor releases and covered by the contract tests. Everything under `_internal` is internal and may change.
