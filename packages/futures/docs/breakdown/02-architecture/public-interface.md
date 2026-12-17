---
id: INFO-053
type: info
title: Futures public interface
summary: The stable futures surface is nine names — GraphFuture, GraphPool, AttemptPolicy, CycleError, AlreadyBoundError, UnboundNodeError, Edge, GraphShape, snapshot — plus the node, policy, pool, mechanics, and shape module paths
date: 2026-12-17
status: current
---

# Futures public interface

## Purpose

The downstream integrator choosing a futures import uses this node to know which nine names and five module paths are stable API; without it, the `_internal` subpackage and the subclass hooks read as supported surface.

---

The futures distribution exposes nine names and five module paths: `node`, `policy`, `pool`, `mechanics`, and `shape`. The package root re-exports the nine names (`packages/futures/src/sequence_extensions/futures/__init__.py:27`, `:29`); the three object module paths export their one object each; `mechanics` is the module path for the generic future helpers and the settlement rule, and `shape` the module path for the read-only graph-shape snapshot whose three names are also re-exported from the package root. The child-process attempt machinery (`_internal.process`, `_internal.attempt`) is private; the one front is `GraphFuture`. With `_internal` private, the module paths and nine names are the whole public surface. `package` below means `sequence_extensions.futures`; `umbrella` means the `sequence_extensions` root; `both` means both, while a row naming only `package` is package-only. Nothing else in the package is public, including the scheduling methods in `_internal`; the five subclass hooks are a supported subclass contract described in (Futures module paths and extension seams) `INFO-055`. Per-method signatures, parameters, returns, and raises are owned by `packages/futures/docs/reference.md:3`; the mechanics behind them are owned by (Futures library mechanics) `INFO-052`. Attempt options and stable error contracts are owned by (Futures attempt options and error contracts) `INFO-054`.

| Public name | Import paths | Role |
| --- | --- | --- |
| `GraphFuture` | both | DAG node; `override`, `graph()`, process/timeout/retry, `cancel()` |
| `GraphPool` | both | Bounded graph evaluator |
| `AttemptPolicy` | both | Frozen attempt options: timeout, retries, retry_delay, on_attempt |
| `CycleError` | package | Cyclic declared graph (`ValueError` subclass) |
| `AlreadyBoundError` | package | Node owned by another pool (`ValueError` subclass) |
| `UnboundNodeError` | package | Node result read before bind (`RuntimeError` subclass) |
| `Edge` | package | Shape edge (`declared` or `returned`); source depends on target |
| `GraphShape` | package | Read-only shape; `render()`, `to_dict()`, `dependents` |
| `snapshot` | package | Alias of `GraphShape.snapshot(roots)` |
| `GraphFuture` static methods | package | `is_dependency`, `iter_postorder`, `dependency_graph` |
| `node` | package | Direct module path: `GraphFuture` |
| `pool` | package | Direct module path: `GraphPool` |
| `policy` | package | Direct module path: `AttemptPolicy` |
| `mechanics` | package | `TimedRun`, `ErrorValue`, 11 helper names, settlement rule |
| `shape` | package | Direct module path: `Edge`, `GraphShape`, `snapshot` |

The settlement rule stays public on purpose and lives on the `mechanics` module path: a `BaseException` raised by a node body must never cross a future boundary (it must be normalised to an ordinary `Exception` so it can cross), and a future must be settled at most once with the cancellation race swallowed. Two callers need that rule — the graph worker and the flow attempt loop — and the attempt loop cannot reuse the graph settlement there because it adds retries, timeouts, and run-log writes. Its only parameters are a `concurrent.futures.Future` and an exception, and the workspace commitments admit a standard artifact at a border (`packages/umbrella/docs/breakdown/00-intent/boundaries-and-library-commitments.md:18`). That wrong split is why it is public, not a convenience. Both helpers are module-level aliases on `mechanics` (internally `Settlement.normalise_exception` and `Settlement.settle_exception`), with no class aliases in its public surface, because their receiver is a `concurrent.futures.Future`, not a graph object; `flow` imports them from `sequence_extensions.futures.mechanics`.

The graph helpers are `GraphFuture` static methods — `is_dependency`, `iter_postorder`, `dependency_graph` — and there is no module-level twin on the facade: a caller who imports only `GraphFuture` reaches the predicate and the walk.

`GraphFuture.override(**named)` merges values by callable parameter name and, once a pool owns the node, invalidates only the target and its same-pool transitive dependents; `GraphFuture.graph()` renders the reachable shape (`node.py:218`, `node.py:274`). `GraphShape.render()` returns deterministic ASCII in dataflow direction and `GraphShape.to_dict()` returns a JSON-friendly description; neither executes nor binds anything (`shape.py:94`, `shape.py:128`). Pool ownership is lazy and single-pool: a pool claims a node on bind and records itself on the node, and a post-bind override serializes with pool binding under the bind lock, rejects an in-flight node before mutation, resets the invalidated path with a bumped evaluation epoch, and leaves settled upstream nodes untouched (`packages/futures/src/sequence_extensions/futures/_internal/binding.py:93`, `node.py:303`). The invalidation mechanics belong to (Futures library mechanics) `INFO-052`.
