---
id: INFO-053
type: info
title: Futures public interface
summary: The stable futures surface is twelve names — GraphFuture, GraphPool, AttemptPolicy, CycleError, AlreadyBoundError, UnboundNodeError, is_dependency, iter_postorder, dependency_graph, normalise_exception, settle_exception — plus the graph_future facade, and the mechanics and shape modules
date: 2026-12-14
status: current
---

# Futures public interface

## Purpose

The downstream integrator choosing a futures import uses this node to know which twelve names and three module paths are stable API; without it, the `_internal` subpackage and the subclass hooks read as supported surface.

---

The futures distribution exposes twelve names and three module paths. `graph_future` is the facade carrying all twelve; `mechanics` is the direct module path for the generic future helpers, and `shape` the direct module path for the read-only graph-shape snapshot. The child-process attempt machinery (`_internal.process`, `_internal.attempt`) is private; the one front is `GraphFuture`. The implementation behind the facade lives in a private `_internal` subpackage, so the module paths and the twelve names are the whole public surface. `package` below means `sequence_extensions.futures`; `umbrella` means the `sequence_extensions` root; `both` means both, while a row naming only `package` is package-only. Nothing else in the package is public, including the scheduling methods in `_internal`; the five subclass hooks are a supported subclass contract described in (Futures module paths and extension seams) `INFO-055`. Per-method signatures, parameters, returns, and raises are owned by `packages/futures/docs/reference.md:3`; the mechanics behind them are owned by (Futures library mechanics) `INFO-052`. Attempt options and stable error contracts are owned by (Futures attempt options and error contracts) `INFO-054`.

| Public name | Import paths | Role |
| --- | --- | --- |
| `GraphFuture` | both | One DAG node; optional process/timeout/retry/on_attempt, `cancel()` |
| `GraphPool` | both | Bounded graph evaluator |
| `AttemptPolicy` | both | Frozen attempt options value object (`timeout`/`retries`/`retry_delay`/`on_attempt`) |
| `CycleError` | package | Cyclic declared graph (`ValueError` subclass) |
| `AlreadyBoundError` | package | Node owned by another pool (`ValueError` subclass) |
| `UnboundNodeError` | package | Node result read before a bind (`RuntimeError` subclass) |
| `is_dependency` | package | Dependency predicate |
| `iter_postorder` | package | Leaves-first dependency walk |
| `dependency_graph` | package | Map each reachable node to its direct graph dependencies |
| `normalise_exception` | package | Normalise `BaseException` to an ordinary `Exception` |
| `settle_exception` | package | Settle `concurrent.futures.Future` once; swallow cancel race |
| `graph_future` | both | Re-export facade carrying all twelve names |
| `mechanics` | package | Direct module path: `TimedRun`, `ErrorValue`, 7 generic future helpers |
| `shape` | package | Direct module path: `Edge`, `GraphShape`, `snapshot` (declared + runtime shape) |

The two value-level helpers stay public on purpose. Together they encode one product rule: a `BaseException` raised by a node body must never cross a future boundary (it must be normalised to an ordinary `Exception` so it can cross), and a future must be settled at most once with the cancellation race swallowed. Two callers need that rule — the graph worker and the flow attempt loop — and the attempt loop cannot reuse the graph settlement there because it adds retries, timeouts, and run-log writes. The rule therefore lives in the lower layer and is public: its only parameters are a `concurrent.futures.Future` and an exception, and the vision admits a standard artifact at a border (`packages/umbrella/docs/breakdown/00-intent/vision.md:47`). Re-implementing it in the child was the wrong split; that is why it is documented as public rather than as a convenience. Both stay module-level only, with no class aliases, because their receiver is a `concurrent.futures.Future`, not a graph object.

`GraphFuture` carries three `staticmethod` aliases of the module-level functions — `GraphFuture.is_dependency`, `GraphFuture.iter_postorder`, and `GraphFuture.dependency_graph` — so a caller who imports only `GraphFuture` and `GraphPool` reaches the common call surface. The module-level names are canonical and are what `flow` imports.
