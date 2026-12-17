---
id: INFO-055
type: info
title: Futures module paths and extension seams
summary: The graph_future, process_future, and mechanics module paths, umbrella re-exports for the facade, and the supported five-hook subclass contract
date: 2026-12-15
status: current
---

# Futures module paths and extension seams

## Purpose

The engineer extending dispatch or choosing a module path on the futures package uses this node for module-path facts, umbrella re-exports, and the supported subclass hooks; without it, internal submodules or private methods look public.

---

`sequence_extensions.futures.graph_future` is also a direct module path. The umbrella re-exports `GraphFuture`, `GraphPool`, `ProcessFuture`, and `graph_future`; it does not re-export the error types, `is_dependency`, `iter_postorder`, `dependency_graph`, `normalise_exception`, or `settle_exception` (`packages/umbrella/src/sequence_extensions/__init__.py:19`).

`sequence_extensions.futures.process_future` is the second module path. `ProcessFuture` runs one callable in a fresh `spawn` child and exposes it as a real `concurrent.futures.Future`, with a per-attempt `timeout` that kills the child, `retries` with `retry_delay`, per-attempt `on_attempt` reporting, and `cancel()`/`kill()` that stop work already started; one child per attempt is what makes those guards real, because a thread cannot be preempted and a `ProcessPoolExecutor` worker cannot be killed on its own. It is part of the library's surface, not an annexe: the library exists to make the awkward parts of `concurrent.futures` usable, and a bounded attempt that can actually be stopped is one of them. Its only package import is the settlement rule it shares with the graph worker, and it imports nothing from `flow`, so run policy, the run log, and audit stay in the flow layer, and either layer can adopt it without inverting an edge.

`sequence_extensions.futures.mechanics` is the third module path. It holds the generic mechanics of working with a `concurrent.futures.Future` — `ErrorValue`, `TimedRun`, `run_with_timeout`, `errors_as_values`, `settle_result`, `forward_settlement`, `cancel_pending`, `resolve_containers`, and `wait_all_ignoring_errors` — with no policy, run log, or run identity, so a caller can use the library on its own and not only through the engine. The nine names are module-level only and exported from `mechanics.__all__`: the module is not in the facade `__all__`, the package root, or the umbrella. `errors_as_values` converts a raised `Exception` into a returned value (`on_error(exc)` or a frozen picklable `ErrorValue`) while a `BaseException` that is not an `Exception` still propagates. It reuses `settle_exception` rather than re-exporting it, and its only package import is that rule, so either layer can adopt it without inverting an edge. Adopting it inside `flow`, replacing the hand-rolled copies, is a separate decision and not part of this surface.

`_schedule_node`, `_ensure_executor`, `_submit_to_executor`, `_resolve_arguments`, and `_settle_exception` are a supported subclass contract, not public names. `_schedule_node` is the base method that locks, handles shutdown-cancel, calls `_ensure_executor`, then `_submit_to_executor`. A subclass overrides `_ensure_executor` (create the executor in `self._executor`) and `_submit_to_executor` (hand a ready node to it, settling `node.future` exactly once and not raising) to change dispatch without touching library internals; the pool settles a dispatch failure with `node._settle_exception(exc)`. These five names are stable across minor releases and covered by the contract tests. Everything else named with a leading underscore is internal and may change.
