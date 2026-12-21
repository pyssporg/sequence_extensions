---
id: INFO-053
type: info
title: Futures public interface
summary: The stable futures surface is 16 names across three public modules — RecursiveFuture, RecursiveGraph, and RecursivePool with helper value types, graph helpers, unpack, and errors; the umbrella re-exports three
date: 2026-12-18
status: current
---

# Futures public interface

## Purpose

The downstream integrator choosing a futures import uses this node to know which 16 names and three public modules are stable API; without it, the `_internal` subpackage and private methods read as supported surface.

---

The futures distribution exposes 16 names across three public modules: `recursive_future.py`, `recursive_graph.py`, and `recursive_pool.py`. The package root re-exports all 16 names (`packages/futures/src/sequence_extensions/futures/__init__.py:1`); each public module exports its own names through `__all__`. `_internal` is private implementation, not surface. Below, `package` means `sequence_extensions.futures`, `umbrella` the `sequence_extensions` root, and `both` both; a row naming only `package` is package-only. Nothing else is public; there is no supported subclass or dispatch hook contract. Module paths are owned by (Futures module paths and extension seams) `INFO-055`, mechanics by (Futures library mechanics) `INFO-052`, and attempt options and error contracts by (Futures attempt options and error contracts) `INFO-054`. Per-method signatures, parameters, returns, and raises are owned by `packages/futures/docs/reference.md:1`.

| Public name | Import paths | Role |
| --- | --- | --- |
| `RecursiveFuture` | both | One step: definition, input and policy override/reset, attempts, lifecycle and resolved-outcome hooks, direct run, raw outcome, cancellation, failure origin |
| `RecursiveGraph` | package | Read-only graph view: traversal, dependency map, validation, shape, failure-origin lookup |
| `RecursivePool` | both | Bounded evaluator: `submit` returns an `Evaluation`; `result` waits |
| `unpack` | package | One step collecting an iterable of futures into a list of resolved values |
| `Evaluation` | package | One evaluation handle: result/exception inspection, done/cancelled, callback, cancel |
| `AttemptPolicy` | both | Frozen attempt options: timeout, retries, retry_delay, on_attempt |
| `GraphShape` | package | Read-only shape snapshot: roots, nodes, edges, dependents, render, to_dict |
| `Edge` | package | Shape edge (`declared` or `returned`); source depends on or returns target |
| `FailureOrigin` | package | Failed step and error behind a failure or cancellation |
| `snapshot` | package | Alias of `GraphShape.snapshot(roots, dependencies=None)` |
| `iter_postorder` | package | Deterministic post-order traversal with caller dependency lookup |
| `dependency_graph` | package | Declared dependency map for reachable future steps |
| `validate` | package | Declared-cycle check with optional dependency lookup |
| `CycleError` | package | Cyclic declared graph or returned work (`ValueError` subclass) |
| `BusyStepError` | package | Step owned by another pool evaluation (`RuntimeError` subclass) |
| `UnavailableInputError` | package | Direct-run future input not settled (`RuntimeError` subclass) |

Surface operations are the documented methods of `RecursiveFuture` (inspection, `policy`, `parameters`, `describe_parameters`, `describe_call`, input and policy override/reset, `clear_state`, `run`, `result`, `exception`, `done`, `cancelled`, `succeeded`, `add_done_callback`, `cancel`, `set_name`, `is_dependency`, and the construction-only `on_resolved(step, status, value, error, origin)` hook fired once per node per pool evaluation when its resolved outcome commits, never by direct `run()`), `RecursiveGraph` (iteration, `dependency_graph`, `validate`, `shape`, `render`, `to_dict`, `failure_origin`), `RecursivePool` (`submit`, `result`, `close`, context manager), and `Evaluation` (result/exception inspection, done/cancelled, completion callback, `cancel`). The read-only `policy` property returns the current frozen `AttemptPolicy`. Argument introspection returns fresh mappings: `describe_parameters(function)` gives `name`, `kind`, `type`, `has_default`, `default`, `required`, and `positional_index`; `describe_call(function, *args, **kwargs)` adds `supplied`, `value`, and `dependency`; the `parameters` property gives the call form for current arguments. Uninspectable callables return `()`; these add methods and properties only, not public names. `override`, `reset_input`, `override_arguments`, `reset_arguments`, `override_policy`, and `reset_policy` bump revision and invalidate the stored outcome and failure origin; input and policy mutation also eagerly clear cached outcomes, failure origin, and execution refs on transitive dependents across declared and recorded returned edges, while dependents keep revision, old `Outcome` cells, and claims, settled `Evaluation` results are preserved, and running evaluations keep start snapshots and claims, so new evaluations can still raise `BusyStepError` until claim release. `clear_state()` stays local and does not invalidate dependents. A read before the next run or evaluation raises `RuntimeError`, and the next evaluation reruns only the changed step and its dependents. `RecursiveGraph`, its `shape()`/`render()`/`to_dict()` methods, `GraphShape.snapshot(..., dependencies=...)`, traversal, and validation all accept a caller-supplied dependency lookup for arbitrary nodes. `_internal` modules and private methods are not public API.
