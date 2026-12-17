---
id: INFO-052
type: info
title: Futures library mechanics
summary: The dependency-graph facet — event-driven callback scheduling over a bounded thread pool, with lazy executor and atexit, pool-owned nodes, claim-only bind, scoped cancellation, chaining, and cycle detection — beside a bounded attempt in a child process
date: 2026-12-10
status: current
---

# Futures library mechanics

## Purpose

The engineer extending or debugging the futures library uses this node to see what its dependency-graph facet guarantees; without it, scheduling, lifetime, and chaining facts scatter across the reference and the source.

---

The dependency-graph facet is `node.py` (one DAG node and its graph-manipulation helpers), `pool.py` (the bounded evaluator), `_internal/binding.py` (claiming reachable nodes and wiring their callbacks), and `_internal/traversal.py` (graph-shape walk and cycle detection); the package root re-exports their six public names. `GraphFuture` owns the declared structure, dependency inspection, argument resolution, and result settlement; `GraphPool` owns ownership claims, scheduler wiring, executors, and cancellation. `_internal/process.py` adds the private child-process attempt engine — one bounded attempt in a fresh child process — so `GraphFuture(process=True)` gets a per-attempt timeout, retries, and cancel/kill that can stop work that a thread cannot; `_internal/attempt.py` holds the exactly-once attempt report claim shared by the thread and process engines. `_internal/thread_attempt.py` is the thread-mode attempt engine behind one node execution and `_internal/chaining.py` forwards returned and process outcomes into the node's future. Scheduling is event-driven: `wire_node` claims a node and attaches one done-callback per pending dependency, and `on_dep_done` re-checks a node once every dependency is done; there is no polling or scheduler loop (`_internal/binding.py:10`, `_internal/binding.py:47`). A node whose dependency settled with an exception, or was itself cancelled, is never submitted: its own future is cancelled, its body never runs, and no exception is borrowed; that cancellation reaches its own dependents by the same rule (`_internal/binding.py:57`, `node.py:336`). A bounded `ThreadPoolExecutor` caps concurrency, `max_workers` defaults to 16, and the executor is created on first dispatch (`pool.py:52`, `pool.py:80`). Pools used without `with` are shut down at interpreter exit by an `atexit` hook over a weak set of live pools (`pool.py:16`).

| Concern | Guarantee |
| --- | --- |
| Bind vs result | `bind` reads no outcome, dispatches by default; `result` binds then waits |
| Cancellation | `__exit__` cancels this pool's nodes only (`pool.py:99`) |
| Dependency failure | The dependent is cancelled, never submitted; cancellation is transitive |
| Ownership | One pool per node (`_internal/binding.py:26`) |
| Idempotence | A lock-guarded `_queued` flag runs a function once (`_internal/binding.py:71`) |
| Chaining | A returned future is bound through the node's installed chain handler and forwarded without a worker (`_internal/binding.py:80`, `_internal/chaining.py:10`) |
| Cycles | A DFS back-edge raises `CycleError` (a `ValueError`) (`_internal/traversal.py:33`) |
| Direction | No sibling import or dependency; see repository architecture document |

A bind never raises a settled node's own exception, while `result(gf, wait_timeout=0)` replays it; that difference is why `node.submit()` uses `bind` (`pool.py:145`). `bind(gf, dispatch=False)` claims and records only, leaving every recorded node unscheduled and creating no executor; a later dispatch-enabled `bind(gf)` still runs them; `result` binds then waits (`pool.py:135`). Graph shape is evaluated by `_internal.traversal.reachable_nodes`, which walks only `GraphFuture` dependencies and detects cycles including a returned future's source node (`_internal/traversal.py:54`). A read-only snapshot of declared and runtime `returned` edges is available off-facade through `sequence_extensions.futures.shape.snapshot`; the facade stays at six names.

The extension seam is a template method and a supported subclass contract. `schedule_node` is the base method: it acquires `_bind_lock`, settles a node as cancelled when the pool is shutting down, calls `ensure_executor`, then `submit_to_executor`, and settles any raised dispatch failure on the node (`pool.py:183`). The contract has five hooks: `schedule_node`, `ensure_executor`, `submit_to_executor`, `resolve_arguments`, and `settle_exception`. `ensure_executor` creates the executor in `self._executor`, and `submit_to_executor` hands a ready node to it, settling `node.future` exactly once and not raising (`pool.py:80`, `pool.py:213`). A dispatch failure is settled with `node.settle_exception(exc)`, which delegates to the public module-level `settle_exception`, leaves a done or cancelled future untouched, and swallows the cancellation race (`pool.py:211`). The stable surface is enumerated by (Futures public interface) `INFO-053`.
