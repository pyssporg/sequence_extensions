---
id: INFO-052
type: info
title: Graph substrate
summary: Event-driven callback scheduling over a bounded thread pool, with lazy executor and atexit, pool-owned nodes, pure bind, scoped cancellation, chaining, and cycle detection
date: 2026-12-10
status: current
---

# Graph substrate

## Purpose

The engineer extending or debugging graph execution uses this node to see what the substrate guarantees; without it, scheduling, lifetime, and chaining facts scatter across the reference and the source.

---

`graph_future.py` is the whole substrate. Scheduling is event-driven: `_wire` attaches one done-callback per pending dependency, and `_on_dep_done` re-checks a node once every dependency is done; there is no polling or scheduler loop (`graph_future.py:255`). A node whose dependency settled with an exception, or was itself cancelled, is never submitted: its own future is cancelled, its body never runs, and no exception is borrowed; that cancellation reaches its own dependents by the same rule (`graph_future.py:291`, `graph_future.py:313`). A bounded `ThreadPoolExecutor` caps concurrency, `max_workers` defaults to 16, and the executor is created on first use (`graph_future.py:416`, `graph_future.py:440`). Pools used without `with` are shut down at interpreter exit by an `atexit` hook over a weak set of live pools (`graph_future.py:20`).

| Concern | Guarantee |
| --- | --- |
| Bind vs result | `bind` reads no outcome; `result` binds then waits (`graph_future.py:530`) |
| Cancellation | `__exit__` cancels this pool's nodes only (`graph_future.py:503`) |
| Dependency failure | The dependent is cancelled, never submitted; cancellation is transitive (`graph_future.py:344`) |
| Ownership | One pool per node; binding elsewhere raises `AlreadyBoundError` (a `ValueError`) (`graph_future.py:625`) |
| Idempotence | A lock-guarded `queued` flag runs a function once (`graph_future.py:364`) |
| Chaining | A returned future is bound and forwarded without a worker (`graph_future.py:390`) |
| Cycles | A DFS back-edge raises `CycleError` (a `ValueError`) (`graph_future.py:102`) |
| Direction | No sibling import or dependency; see [architecture](/docs/architecture.md) |

A pure bind never raises a settled node's own exception, while `result(gf, wait_timeout=0)` replays it; that difference is why `node.submit()` uses `bind` (`graph_future.py:540`).

The extension seam is a template method. `_submit_node` is the base method: it acquires `_bind_lock`, settles a node as cancelled when the pool is shutting down, calls `_ensure_executor`, then `_dispatch`, and settles any raised dispatch failure on the node (`graph_future.py:554`). A subclass overrides two hooks: `_ensure_executor` creates the executor in `self._executor`, and `_dispatch` hands a ready node to it, settling `node.future` exactly once and not raising (`graph_future.py:584`). A dispatch failure is settled with `settle_exception`, which leaves a done future untouched and swallows the cancellation race (`graph_future.py:582`). The stable surface is enumerated by (Graph public interface) `INFO-053`.
