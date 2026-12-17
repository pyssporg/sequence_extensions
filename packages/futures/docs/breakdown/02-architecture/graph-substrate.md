---
id: INFO-052
type: info
title: Futures library mechanics
summary: The dependency-graph facet — event-driven bounded-pool scheduling, pool ownership, claim-only bind, scoped cancellation, chaining, cycle detection, named override invalidation with epoch guard, and shape snapshots — beside a bounded child-process attempt
date: 2026-12-17
status: current
---

# Futures library mechanics

## Purpose

The engineer extending or debugging the futures library uses this node to see what its dependency-graph facet guarantees; without it, scheduling, lifetime, and chaining facts scatter across the reference and the source.

---

The dependency-graph facet is `node.py` (one DAG node and its graph-manipulation helpers), `pool.py` (the bounded evaluator), `shape.py` (read-only shape snapshot), `packages/futures/src/sequence_extensions/futures/_internal/binding.py` (`PoolBinding`: claim, wiring, override invalidation), and `packages/futures/src/sequence_extensions/futures/_internal/traversal.py` (`Traversal`: post-order walk and cycle detection); the package root re-exports their nine public names (`packages/futures/src/sequence_extensions/futures/__init__.py:29`). `GraphFuture` owns declared structure, dependency inspection (`is_dependency`/`dependency_future`), argument resolution, settlement, `override`, and `graph()`; `GraphPool` owns ownership claims, scheduler wiring, executors, cancellation, and `shutdown_live_pools` (`pool.py:42`). `packages/futures/src/sequence_extensions/futures/_internal/process.py` adds `ProcessAttempt` for `GraphFuture(process=True)`; `packages/futures/src/sequence_extensions/futures/_internal/attempt.py` holds `AttemptClaim` and `Attempt.report_attempt`; `packages/futures/src/sequence_extensions/futures/_internal/thread_attempt.py` is the thread attempt engine and `packages/futures/src/sequence_extensions/futures/_internal/chaining.py` forwards returned and process outcomes. Scheduling is event-driven: `PoolBinding.wire_node` claims a node and attaches one done-callback per pending dependency, and `on_dep_done` re-checks once every dependency is done; there is no polling (`packages/futures/src/sequence_extensions/futures/_internal/binding.py:15`, `packages/futures/src/sequence_extensions/futures/_internal/binding.py:57`). A node whose dependency failed or was cancelled is never submitted: its future is cancelled, its body never runs, and cancellation reaches its dependents (`packages/futures/src/sequence_extensions/futures/_internal/binding.py:88`, `node.py:412`). A bounded `ThreadPoolExecutor` caps concurrency, `max_workers` defaults to 16, and the executor is created on first dispatch (`pool.py:49`, `pool.py:77`); pools used without `with` shut down at exit through the weak-set atexit hook (`pool.py:16`, `pool.py:222`).

| Concern | Guarantee |
| --- | --- |
| Bind vs result | `bind` reads no outcome; `result` binds then waits (`pool.py:132`) |
| Cancellation | `__exit__` cancels this pool's nodes only (`pool.py:96`) |
| Dependency failure | Dependent cancelled; transitive (`packages/futures/src/sequence_extensions/futures/_internal/binding.py:88`) |
| Ownership | One pool per node (`packages/futures/src/sequence_extensions/futures/_internal/binding.py:29`) |
| Override | Subtree reset; in-flight refused; epoch guard (`packages/futures/src/sequence_extensions/futures/_internal/binding.py:93`) |
| Idempotence | Lock-guarded `_queued` runs a function once (`packages/futures/src/sequence_extensions/futures/_internal/binding.py:80`) |
| Chaining | Returned future bound and forwarded (`packages/futures/src/sequence_extensions/futures/_internal/binding.py:34`) |
| Cycles | DFS back-edge raises `CycleError` (`packages/futures/src/sequence_extensions/futures/_internal/traversal.py:36`) |
| Shape | Declared plus returned edges; read-only views (`shape.py:178`) |
| Direction | No sibling import or dependency; see architecture document |

Named override merges by callable parameter name through `Arguments.merge_named` (`node.py:274`, `packages/futures/src/sequence_extensions/futures/_internal/arguments.py:45`). Before bind it merges arguments and recomputes dependencies. After bind, `PoolBinding.override_node` holds the pool bind lock, builds same-pool dependent edges from declared and returned futures, rejects with `RuntimeError` before mutation if the target or any invalidated dependent is started and not settled, resets the target and every transitive dependent, clears their attached-dependency records, and installs the merged arguments and recomputed dependencies (`packages/futures/src/sequence_extensions/futures/_internal/binding.py:93`). Reset bumps each node's `_epoch`, replaces the future, and clears queued, started, cancellation, attempt, and returned-future state (`node.py:303`); binding callbacks, execution, settlement, and chaining discard stale results whose epoch differs (`packages/futures/src/sequence_extensions/futures/_internal/binding.py:60`, `node.py:450`, `packages/futures/src/sequence_extensions/futures/_internal/chaining.py:21`). Settled upstream nodes are untouched; the next `pool.result(...)` re-wires and re-runs only the invalidated path. Legacy `override_arguments` and `reset_arguments` stay pre-bind wholesale and raise `AlreadyBoundError` after bind (`node.py:231`, `node.py:253`).

A bind never raises a settled node's own exception, while `result(graph_future, wait_timeout=0)` replays it (`pool.py:132`, `pool.py:142`). `bind(graph_future, dispatch=False)` claims and records only, schedules nothing, and creates no executor; a later dispatch-enabled `bind(graph_future)` still runs the nodes (`pool.py:142`). Shape inspection is `GraphShape.snapshot` in `shape.py`, which walks declared dependencies and returned futures in post-order and raises `CycleError` on a cycle (`shape.py:170`). `GraphShape.render` returns deterministic ASCII in dataflow direction (dependency -> dependent) with `declared`/`returned` kinds, `GraphShape.to_dict` returns indices and dataflow edges, and `GraphFuture.graph()` is the node convenience (`shape.py:94`, `shape.py:128`, `node.py:218`); rendering and serialization execute and bind nothing. The facade exports `Edge`, `GraphShape`, and `snapshot` among its nine names.

The extension seam is a template method and supported subclass contract. `schedule_node` locks, settles cancelled on shutdown, calls `ensure_executor`, then `submit_to_executor`, and settles dispatch failures on the node (`pool.py:180`). The five hooks are `schedule_node`, `ensure_executor`, `submit_to_executor`, `resolve_arguments`, and `settle_exception`. `ensure_executor` creates the executor in `self._executor`, and `submit_to_executor` hands a ready node to it, settling `node.future` exactly once and not raising (`pool.py:77`, `pool.py:210`). A dispatch failure uses `node.settle_exception(exc)`, delegating to the shared `Settlement.settle_exception` rule (public as `mechanics.settle_exception`), leaving done or cancelled futures untouched and swallowing the cancellation race (`pool.py:208`). The stable surface is enumerated by (Futures public interface) `INFO-053`.
