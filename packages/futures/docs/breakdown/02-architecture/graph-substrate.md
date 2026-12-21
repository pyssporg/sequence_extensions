---
id: INFO-052
type: info
title: Futures library mechanics
summary: The three futures surfaces — an atomic step with direct execution, a read-only graph kernel for traversal, shape, validation, and failure origin, and a bounded pool with per-evaluation claims, returned-work resolution, selective reuse, deferred force, and scoped cancellation — beside a shared thread/process attempt engine
date: 2026-12-18
status: current
---

# Futures library mechanics

## Purpose

The engineer extending or debugging the futures library uses this node to see what its three public surfaces guarantee; without it, scheduling, lifetime, and returned-work resolution facts scatter across the reference and the source.

---

The package is three public modules (`recursive_future.py`, `recursive_graph.py`, `recursive_pool.py`) over `packages/futures/src/sequence_extensions/futures/_internal/` (`core`, `state`, `outcome`, `arguments`, `policy`, `attempt`, `engine`, `child`, `timeout`, `errors`, `claims`, `evaluation`, `resolution`, `wait_graph`, `invalidation`). `RecursiveFuture` owns definition, inputs, policy, hooks, run, outcome, cancellation; `RecursiveGraph` owns traversal, validation, dependencies, shape, failure origin; `RecursivePool` owns lifecycle, dispatch, `submit`/`result`, `Evaluation`. `StepState` holds state under one lock; `Evaluation` owns entries, claims, scheduling, cancellation, result. Dependency resolution attaches a done callback; a step with a failed/cancelled dependency, including returned work, never submits, cancels its outcome and dependents. Bounded `ThreadPoolExecutor` (`max_workers` 16; `recursive_pool.py:26`, `:43`); pools without `with` shut down via `LIVE_POOLS` (`recursive_pool.py:15`).

| Concern | Guarantee |
| --- | --- |
| Submit vs result | `submit` returns an `Evaluation`; `result` waits on it |
| Direct run | `run()` returns the fresh raw body result; unsettled, failed, or cancelled future inputs raise `UnavailableInputError` without running |
| Cancellation | `Evaluation.cancel()` cancels pending work; running work continues; other evaluations are unaffected |
| Dependency failure | Dependents cancel transitively and never run; independent branches continue; the error reaches the caller |
| Ownership | Evaluations claim steps on reach; a non-force evaluation reaching an owned step rejects with `BusyStepError`, keeping results; `run()` claims nothing and may overlap |
| Force | `force=True` reruns reachable steps once per evaluation; busy root defers until release; current run unaffected |
| Exact result vs resolved | `result`/`run` are the body result, possibly returned; evaluation resolves returned `RecursiveFuture`/plain `Future` chains recursively at root and dependencies, plain futures value-only; each node's resolved outcome is reported once per evaluation through its `on_resolved` hook |
| Containers and `unpack` | List/tuple/dict/set/frozenset values are opaque: futures inside them are not edges and never run; `unpack(iterable)` returns one step collecting an iterable of futures into a list of resolved values (nested containers are not traversed) |
| Reuse | Unchanged steps reuse outcomes; input/policy override/reset or clearing invalidates target and bumps revision; input/policy changes eagerly clear transitive dependents across declared and returned edges; next evaluation reruns changed steps and dependents |
| Failure origin | Origin survives only while the cancelled outcome is current; clearing, input/policy invalidation, or new execution clears it on target and invalidated dependents; direct cancellation has none |
| Shape | Snapshot walks declared dependencies or caller `dependencies=` lookup plus last returned `RecursiveFuture` edge; read-only, deterministic, no plain futures |
| Cycles | Declared DFS back-edge raises `CycleError` on traversal, validation, snapshot; cycles across declared edges, returned work, or plain futures fail in evaluation |

`_internal` modules: `resolution.Resolver` resolves outcomes, returned work, and plain-future chains; `wait_graph.WaitGraph` unifies declared and returned wait edges; `claims.StepClaims` holds transient claims and release waiters; `engine.run_attempts` is the shared attempt loop; `invalidation` keeps weak reverse edges over `StepState` for declared and returned edges; `arguments.Arguments` backs `describe_parameters`, `describe_call`, `parameters`. It imports no public module.

Input mutation (`override`, `reset_input`, `override_arguments`, `reset_arguments`) merges through `_internal.arguments`, recomputes dependencies, bumps revision, invalidates target outcome/failure origin; policy mutation (`override_policy` partial `timeout`/`retries`/`retry_delay`, `reset_policy` restoring construction policy) validates through `AttemptPolicy`, preserves `on_attempt`, bumps revision; failed validation mutates nothing. Both eagerly clear cached outcomes, failure origin, and execution refs on transitive dependents across declared and recorded returned edges; dependents keep revision, `Outcome` cells, claims; settled `Evaluation` results stay; running evaluations keep start snapshots and claims, so new evaluations can still raise `BusyStepError` until claim release; `force` and reuse semantics are unchanged. Mutations work any time; a running attempt keeps its snapshot; next evaluation reruns changed target and dependents. Resets restore defaults, detach removed edges. Returned-edge registry updates commit atomically with returned metadata on result/failure/cancel, removing stale edges on new outcome start; generation guards ignore stale callbacks, executions, settlements, recording. `clear_state()` is local, changes no inputs, edges, or dependents, and blocks late settlement without stopping running work.

`submit(step, *, force=False)` validates declared cycles, creates and starts an `Evaluation`; `result(step, timeout=None, *, force=False)` submits and waits. Returned `RecursiveFuture` work joins that evaluation; plain futures are value-only; returned-work cycles raise `CycleError`. Inner failure or cancellation cancels dependents with that origin; `submit` never raises settled exceptions. `RecursiveGraph` traversal/shape/render/to_dict/snapshot honor a dependency lookup; snapshots add the last returned edge, executing or mutating nothing; `failure_origin(node)` returns the current origin. Surface: (Futures public interface) `INFO-053`.
