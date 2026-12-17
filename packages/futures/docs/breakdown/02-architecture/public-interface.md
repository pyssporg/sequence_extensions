---
id: INFO-053
type: info
title: Futures public interface
summary: The stable futures surface is six names — GraphFuture, GraphPool, AttemptPolicy, CycleError, AlreadyBoundError, UnboundNodeError — plus the node, policy, pool, mechanics, and shape module paths
date: 2026-12-14
status: current
---

# Futures public interface

## Purpose

The downstream integrator choosing a futures import uses this node to know which six names and five module paths are stable API; without it, the `_internal` subpackage and the subclass hooks read as supported surface.

---

The futures distribution exposes six names and five module paths: `node`, `policy`, `pool`, `mechanics`, and `shape`. The package root re-exports the six names; the three object module paths export their one object each; `mechanics` is the module path for the generic future helpers and the settlement rule, and `shape` the module path for the read-only graph-shape snapshot. The child-process attempt machinery (`_internal.process`, `_internal.attempt`) is private; the one front is `GraphFuture`. The rest of the implementation lives in the private `_internal` subpackage, so the module paths and the six names are the whole public surface. `package` below means `sequence_extensions.futures`; `umbrella` means the `sequence_extensions` root; `both` means both, while a row naming only `package` is package-only. Nothing else in the package is public, including the scheduling methods in `_internal`; the five subclass hooks are a supported subclass contract described in (Futures module paths and extension seams) `INFO-055`. Per-method signatures, parameters, returns, and raises are owned by `packages/futures/docs/reference.md:3`; the mechanics behind them are owned by (Futures library mechanics) `INFO-052`. Attempt options and stable error contracts are owned by (Futures attempt options and error contracts) `INFO-054`.

| Public name | Import paths | Role |
| --- | --- | --- |
| `GraphFuture` | both | One DAG node; optional process/timeout/retry/on_attempt, `cancel()` |
| `GraphPool` | both | Bounded graph evaluator |
| `AttemptPolicy` | both | Frozen attempt options value object (`timeout`/`retries`/`retry_delay`/`on_attempt`) |
| `CycleError` | package | Cyclic declared graph (`ValueError` subclass) |
| `AlreadyBoundError` | package | Node owned by another pool (`ValueError` subclass) |
| `UnboundNodeError` | package | Node result read before a bind (`RuntimeError` subclass) |
| `GraphFuture.is_dependency`, `GraphFuture.iter_postorder`, `GraphFuture.dependency_graph` | package | The graph helpers as static methods on the node class |
| `node` | package | Direct module path: `GraphFuture` |
| `pool` | package | Direct module path: `GraphPool` |
| `policy` | package | Direct module path: `AttemptPolicy` |
| `mechanics` | package | Direct module path: `TimedRun`, `ErrorValue`, 7 generic future helpers, `normalise_exception`, `settle_exception` |
| `shape` | package | Direct module path: `Edge`, `GraphShape`, `snapshot` (declared + runtime shape) |

The settlement rule stays public on purpose and lives on the `mechanics` module path: a `BaseException` raised by a node body must never cross a future boundary (it must be normalised to an ordinary `Exception` so it can cross), and a future must be settled at most once with the cancellation race swallowed. Two callers need that rule — the graph worker and the flow attempt loop — and the attempt loop cannot reuse the graph settlement there because it adds retries, timeouts, and run-log writes. Its only parameters are a `concurrent.futures.Future` and an exception, and the vision admits a standard artifact at a border (`packages/umbrella/docs/breakdown/00-intent/vision.md:47`). Re-implementing it in the child was the wrong split; that is why it is documented as public rather than as a convenience. Both helpers are module-level aliases on `mechanics` (internally `Settlement.normalise_exception` and `Settlement.settle_exception`), with no class aliases in its public surface, because their receiver is a `concurrent.futures.Future`, not a graph object; `flow` imports them from `sequence_extensions.futures.mechanics`.

The graph helpers are `GraphFuture` static methods — `is_dependency`, `iter_postorder`, `dependency_graph` — and there is no module-level twin on the facade: a caller who imports only `GraphFuture` reaches the predicate and the walk.
