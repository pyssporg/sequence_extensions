---
id: INFO-053
type: info
title: Futures public interface
summary: The stable futures surface is eleven names — GraphFuture, GraphPool, ProcessFuture, CycleError, AlreadyBoundError, UnboundNodeError, is_dependency, iter_postorder, dependency_graph, normalise_exception, settle_exception — plus the graph_future facade, the process_future module, and the mechanics module
date: 2026-12-14
status: current
---

# Futures public interface

## Purpose

The downstream integrator choosing a futures import uses this node to know which eleven names and three module paths are stable API; without it, private submodules and hooks read as supported surface.

---

The futures distribution exposes eleven names and three module paths. `graph_future` is the facade carrying all eleven; `process_future` is the direct module path for `ProcessFuture`, and `mechanics` the direct module path for the generic future helpers. The implementation behind the facade is split into private submodules, so the module paths and the eleven names are the whole public surface. `package` below means `sequence_extensions.futures`; `umbrella` means the `sequence_extensions` root. Nothing else in the package is public, including the leading-underscore scheduling methods; the five subclass hooks are a supported subclass contract described in (Futures module paths and extension seams) `INFO-055`. Per-method signatures, parameters, returns, and raises are owned by `packages/futures/docs/reference.md`; the mechanics behind them are owned by (Futures library mechanics) `INFO-052`. Attempt options and stable error contracts are owned by (Futures attempt options and error contracts) `INFO-054`.

| Public name | Import paths | Role |
| --- | --- | --- |
| `GraphFuture` | package, umbrella | One DAG node; optional process/timeout/retry/on_attempt options and `cancel()` |
| `GraphPool` | package, umbrella | Bounded graph evaluator |
| `ProcessFuture` | package, umbrella | One bounded attempt in a child process, with timeout, retries, on_attempt, and cancel/kill |
| `CycleError` | package only | Cyclic declared graph (`ValueError` subclass) |
| `AlreadyBoundError` | package only | Node owned by another pool (`ValueError` subclass) |
| `UnboundNodeError` | package only | Node result read before a bind (`RuntimeError` subclass) |
| `is_dependency` | package only | Dependency predicate |
| `iter_postorder` | package only | Leaves-first dependency walk |
| `dependency_graph` | package only | Map each reachable node to its direct graph dependencies |
| `normalise_exception` | package only | Normalise a `BaseException` to an ordinary `Exception` so it can cross a future boundary |
| `settle_exception` | package only | Settle a `concurrent.futures.Future` once, swallowing the cancellation race |
| `graph_future` | umbrella, package | Re-export facade carrying all eleven names |
| `process_future` | package only | Direct module path holding `ProcessFuture` |
| `mechanics` | package only | Direct module path holding `TimedRun`, `ErrorValue`, and the seven generic future helpers |

The two value-level helpers stay public on purpose. Together they encode one product rule: a `BaseException` raised by a node body must never cross a future boundary, and a future must be settled at most once with the cancellation race swallowed. Two callers need that rule — the graph worker and the flow attempt loop — and the attempt loop cannot reuse the graph settlement there because it adds retries, timeouts, and run-log writes. The rule therefore lives in the lower layer and is public: its only parameters are a `concurrent.futures.Future` and an exception, and the vision admits a standard artifact at a border (`packages/umbrella/docs/breakdown/00-intent/vision.md:47`). Re-implementing it in the child was the wrong split; that is why it is documented as public rather than as a convenience. Both stay module-level only, with no class aliases, because their receiver is a `concurrent.futures.Future`, not a graph object.

`GraphFuture` carries three `staticmethod` aliases of the module-level functions — `GraphFuture.is_dependency`, `GraphFuture.iter_postorder`, and `GraphFuture.dependency_graph` — so a caller who imports only `GraphFuture` and `GraphPool` reaches the common call surface. The module-level names are canonical and are what `flow` imports.
