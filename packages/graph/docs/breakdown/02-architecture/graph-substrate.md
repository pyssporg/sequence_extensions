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

`graph_future.py` is the whole substrate. Scheduling is event-driven: `_wire` attaches one done-callback per pending dependency, and `_on_dep_done` submits a node once every dependency is done; there is no polling or scheduler loop (`graph_future.py:224`). A bounded `ThreadPoolExecutor` caps concurrency, `max_workers` defaults to 16, and the executor is created on first use (`graph_future.py:377`, `graph_future.py:401`). Pools used without `with` are shut down at interpreter exit by an `atexit` hook over a weak set of live pools (`graph_future.py:20`).

| Concern | Guarantee |
| --- | --- |
| Bind vs result | `bind` reads no outcome; `result` binds then waits (`graph_future.py:447`) |
| Cancellation | `__exit__` cancels this pool's nodes only (`graph_future.py:420`) |
| Ownership | One pool per node; binding elsewhere raises `ValueError` (`graph_future.py:526`) |
| Idempotence | A lock-guarded `queued` flag runs a function once (`graph_future.py:233`) |
| Chaining | A returned future is bound and forwarded without a worker (`graph_future.py:288`) |
| Cycles | A DFS back-edge raises `ValueError` (`graph_future.py:49`) |
| Direction | No sibling import or dependency; see [architecture](/docs/architecture.md) |

A pure bind never raises a settled node's own exception, while `result(gf, timeout=0)` replays it; that difference is why `node.submit()` uses `bind` (`graph_future.py:457`).

Two methods are extension contracts, not public API. `_submit_node` receives a bound node whose dependencies are resolved; an override must settle `node.future` exactly once and must not raise, which is how a
caller's own subclass changes dispatch without touching graph internals
(`graph_future.py:471`). `set_exception_if_pending` settles a node unless cancellation won the race, so an extension can report a failure without overwriting a cancelled future (`graph_future.py:327`). The stable surface is enumerated by (Graph public interface) `INFO-053`.
