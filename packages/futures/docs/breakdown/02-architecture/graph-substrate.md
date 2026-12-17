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

The dependency-graph facet is `_node.py` (one DAG node), `_pool.py` (the bounded evaluator), and `_traversal.py` (the dependency walk); `graph_future.py` re-exports their public names. `process_future.py` adds `ProcessFuture`, one bounded attempt in a fresh child process, so a per-attempt timeout, retries, and cancel/kill can stop work that a thread cannot. Scheduling is event-driven: `_wire` attaches one done-callback per pending dependency, and `_on_dep_done` re-checks a node once every dependency is done; there is no polling or scheduler loop (`_node.py:173`, `_node.py:210`). A node whose dependency settled with an exception, or was itself cancelled, is never submitted: its own future is cancelled, its body never runs, and no exception is borrowed; that cancellation reaches its own dependents by the same rule (`_node.py:219`, `_node.py:242`). A bounded `ThreadPoolExecutor` caps concurrency, `max_workers` defaults to 16, and the executor is created on first dispatch (`_pool.py:50`, `_pool.py:74`). Pools used without `with` are shut down at interpreter exit by an `atexit` hook over a weak set of live pools (`_pool.py:18`).

| Concern | Guarantee |
| --- | --- |
| Bind vs result | `bind` reads no outcome, dispatches by default; `result` binds then waits |
| Cancellation | `__exit__` cancels this pool's nodes only (`_pool.py:94`) |
| Dependency failure | The dependent is cancelled, never submitted; cancellation is transitive |
| Ownership | One pool per node |
| Idempotence | A lock-guarded `_queued` flag runs a function once (`_node.py:239`) |
| Chaining | A returned future is bound and forwarded without a worker (`_node.py:265`) |
| Cycles | A DFS back-edge raises `CycleError` (a `ValueError`) (`_traversal.py:33`) |
| Direction | No sibling import or dependency; see repository architecture document |

A bind never raises a settled node's own exception, while `result(gf, wait_timeout=0)` replays it; that difference is why `node.submit()` uses `bind` (`_pool.py:142`). `bind(gf, dispatch=False)` claims and records only, leaving every recorded node unscheduled and creating no executor; a later dispatch-enabled `bind(gf)` still runs them; `result` binds then waits (`_pool.py:132`). One pool owns each node: the claim is checked and taken under the node lock, so a second pool raises `AlreadyBoundError` (a `ValueError`) (`_node.py:188`).

The extension seam is a template method and a supported subclass contract. `_schedule_node` is the base method: it acquires `_bind_lock`, settles a node as cancelled when the pool is shutting down, calls `_ensure_executor`, then `_submit_to_executor`, and settles any raised dispatch failure on the node (`_pool.py:160`). The contract has five hooks: `_schedule_node`, `_ensure_executor`, `_submit_to_executor`, `_resolve_arguments`, and `_settle_exception`. `_ensure_executor` creates the executor in `self._executor`, and `_submit_to_executor` hands a ready node to it, settling `node.future` exactly once and not raising (`_pool.py:74`, `_pool.py:194`). A dispatch failure is settled with `node._settle_exception(exc)`, which delegates to the public module-level `settle_exception`, leaves a done or cancelled future untouched, and swallows the cancellation race (`_pool.py:192`). The stable surface is enumerated by (Futures public interface) `INFO-053`.
