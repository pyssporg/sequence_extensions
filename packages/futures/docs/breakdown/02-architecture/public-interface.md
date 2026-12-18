---
id: INFO-053
type: info
title: Futures public interface
summary: The stable futures surface is seven names — AttemptPolicy, CycleError, Edge, RecursiveFuture, RecursivePool, GraphShape, snapshot — plus the node, policy, pool, mechanics, and shape module paths
date: 2026-12-18
status: current
---

# Futures public interface

## Purpose

The downstream integrator choosing a futures import uses this node to know which seven names and five module paths are stable API; without it, the `_internal` subpackage and the subclass hooks read as supported surface.

---

The futures distribution exposes seven names and five module paths: `node`, `policy`, `pool`, `mechanics`, and `shape`. The package root re-exports the seven names (`packages/futures/src/sequence_extensions/futures/__init__.py:1`); each object module path exports its object; `mechanics` holds the generic future helpers and settlement rule, and `shape` the read-only graph-shape snapshot whose three names are also re-exported from the package root. The child-process attempt machinery (`_internal.process`, `_internal.attempt`) is private; the one front is `RecursiveFuture`. With `_internal` private, the module paths and seven names are the whole public surface. Below, `package` means `sequence_extensions.futures`, `umbrella` the `sequence_extensions` root, and `both` both; a row naming only `package` is package-only. Nothing else is public; the subclass contract is described in (Futures module paths and extension seams) `INFO-055`. Per-method signatures, parameters, returns, and raises are owned by `packages/futures/docs/reference.md:1`; the mechanics behind them are owned by (Futures library mechanics) `INFO-052`. Attempt options and stable error contracts are owned by (Futures attempt options and error contracts) `INFO-054`.

| Public name | Import paths | Role |
| --- | --- | --- |
| `RecursiveFuture` | both | DAG node; exact result, override/reset, graph, attempts, cancel, cause |
| `RecursivePool` | both | Bounded evaluator; outcome future from `submit`, waits in `result` |
| `AttemptPolicy` | both | Frozen attempt options: timeout, retries, retry_delay, on_attempt |
| `CycleError` | package | Cyclic declared graph or returned work (`ValueError` subclass) |
| `Edge` | package | Shape edge (`declared` or `returned`); source depends on or returns target |
| `GraphShape` | package | Read-only shape; `render()`, `to_dict()`, `dependents` |
| `snapshot` | package | Alias of `GraphShape.snapshot(roots)` |
| `RecursiveFuture` static methods | package | `is_dependency`, `iter_postorder`, `dependency_graph` |
| `node` | package | Direct module path: `RecursiveFuture` |
| `pool` | package | Direct module path: `RecursivePool` |
| `policy` | package | Direct module path: `AttemptPolicy` |
| `mechanics` | package | `TimedRun`, `ErrorValue`, 11 helper names, settlement rule |
| `shape` | package | Direct module path: `Edge`, `GraphShape`, `snapshot` |

The settlement rule stays public on purpose and lives on the `mechanics` module path: a `BaseException` raised by a node body must never cross a future boundary (it must be normalised to an ordinary `Exception` so it can cross), and a future must be settled at most once with the cancellation race swallowed. Two callers need that rule — the graph worker and the flow attempt loop — and the attempt loop cannot reuse the graph settlement there because it adds retries, timeouts, and run-log writes. Its only parameters are a `concurrent.futures.Future` and an exception, and workspace commitments admit a standard artifact at a border (`packages/umbrella/docs/breakdown/00-intent/boundaries-and-library-commitments.md:18`). That wrong split is why it is public, not a convenience. Both helpers are module-level aliases on `mechanics` (internally `Settlement.normalise_exception` and `Settlement.settle_exception`), with no class aliases in its public surface, because their receiver is a `concurrent.futures.Future`, not a graph object; `flow` imports them from `sequence_extensions.futures.mechanics`.

The graph helpers are `RecursiveFuture` static methods — `is_dependency`, `iter_postorder`, `dependency_graph`, `validate` — with no module-level twin, reachable by importing only `RecursiveFuture`. Its public seams are `execute`, settlement, and `cancellation_cause`. Its own `result`/`run`/`execute` are exactly the body result; `run()` executes the body fresh on every call, `result()` reuses the stored outcome, and pool resolution runs through `RecursivePool.submit`/`result`.

`RecursiveFuture.override(**named)`, `RecursiveFuture.reset_override(name)`, and legacy `override_arguments`/`reset_arguments` mutate only stored arguments and dependencies and bump the node's revision; they are independent of pools and execution state, work at any time including during a running evaluation, and reject invalid or reserved names with `TypeError` before mutation. A running attempt finishes with its start snapshot and result; the next evaluation detects the revision and selectively re-runs the changed target plus downstream dependents, reusing settled upstream. An active override persists until replaced or reset; a reset restores the baseline and detaches a future dependency edge. `RecursiveFuture.graph()` renders the shape (`node.py:218`, `node.py:274`). `GraphShape.render()` returns deterministic ASCII and `to_dict()` JSON-friendly data without executing or starting evaluation (`shape.py:94`, `shape.py:128`). Invalidation mechanics belong to (Futures library mechanics) `INFO-052`.
