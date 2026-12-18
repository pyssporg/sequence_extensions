---
id: INFO-052
type: info
title: Futures library mechanics
summary: The dependency-graph facet — event-driven bounded-pool scheduling, unowned nodes, exact node results with recursive pool-resolved returned work, submit/result and single-flight, lazy revision-driven re-evaluation, scoped cancellation, cycle detection, and shape snapshots — beside a bounded child-process attempt
date: 2026-12-18
status: current
---

# Futures library mechanics

## Purpose

The engineer extending or debugging the futures library uses this node to see what its dependency-graph facet guarantees; without it, scheduling, lifetime, and returned-work resolution facts scatter across the reference and the source.

---

The facet is `node.py` (DAG node, graph helpers), `pool.py` (bounded evaluator), `shape.py` (read-only snapshot), `packages/futures/src/sequence_extensions/futures/_internal/scheduling.py:1` (`PoolScheduling`: evaluation start, single-flight, callbacks, revision re-evaluation), `packages/futures/src/sequence_extensions/futures/_internal/resolution.py:1` (`Resolution`: returned-chain resolution, wait-edge cycle guards, dependency materialization), and `packages/futures/src/sequence_extensions/futures/_internal/traversal.py:1` (`Traversal`: post-order, cycle detection, validation); the root re-exports seven names (`packages/futures/src/sequence_extensions/futures/__init__.py:1`). `RecursiveFuture` owns declared structure, dependency inspection, argument resolution, exact settlement, `execute`, `cancellation_cause`, `override`, `reset_override`, and `graph()`; `RecursivePool` owns scheduler wiring, executors, the outcome future from `submit`, scheduled-work cancellation, and `shutdown_live_pools` (`pool.py:20`). Scheduling is event-driven: `PoolScheduling` attaches a done-callback per pending dependency resolution. A node whose dependency failed or was cancelled, including through returned work, is never submitted: its future is cancelled, its body never runs, and cancellation reaches dependents (`scheduling.py:101`). A bounded `ThreadPoolExecutor` caps concurrency (`max_workers` default 16, created on first dispatch; `pool.py:52`, `pool.py:82`); pools without `with` shut down at exit via the weak-set hook (`pool.py:17`, `pool.py:236`).

| Concern | Guarantee |
| --- | --- |
| Submit vs result | `submit` returns the pool-resolved outcome future; `result` waits on it |
| Cancellation | `__exit__` cancels this pool's pending work/outcomes (`pool.py:101`) |
| Dependency failure | Dependent cancelled; transitive through returned work (`scheduling.py:101`) |
| Ownership | None; nodes unclaimed; two pools may submit one graph |
| Exact result | Raw future, `result`, `run`, `execute` are exactly the body result |
| Returned work | Pool resolves returned chains at root and dependency inputs; no worker waits |
| Cycles | Declared DFS back-edge or returned-work cycle raises `CycleError` (`traversal.py:36`) |
| Shape | Declared dependencies plus last recorded returned edge; read-only; plain futures absent |

Named override/reset match parameter names through `Arguments.merge_named` and `Arguments.reset_named` (`node.py:274`, `packages/futures/src/sequence_extensions/futures/_internal/arguments.py:1`). They mutate stored arguments and dependencies and bump the revision; they are independent of pools, execution state, and futures; they work at any time and reject invalid names with `TypeError` before mutation. A running attempt keeps its starting snapshot/result. The next evaluation selectively re-runs the changed target and downstream dependents, reusing settled upstream. A reset restores an explicit input or default and detaches a future dependency edge; removing an override counts as a change. Stale callbacks, execution, settlement, and returned-edge recording from an earlier revision cannot settle the new result (`chaining.py:16`).

`submit(graph_future)` starts or ensures evaluation and returns a pool-side outcome future resolving returned `RecursiveFuture`/plain `Future` chains recursively to the final value; `result` waits on it and replays its outcome; `submit` never raises settled node exceptions. The outcome future is distinct from the node's raw `future`, equal to the body result. Repeat `submit`/`result` on an unchanged graph returns cache; single-flight joins the current evaluation. A standalone `run` executes the body fresh and never reuses the stored outcome; reading it is `result`. Same-graph returned `RecursiveFuture` work joins the same evaluation; returned plain futures are joined value-only. Returned-work cycles raise `CycleError`; inner failure or cancellation surfaces on the outcome and cancels dependents with that cause. Standalone `run`, `execute`, and `result` do not resolve or schedule returned work. `GraphShape.snapshot` walks declared dependencies plus the last returned `RecursiveFuture` edge recorded at body return and raises `CycleError` on a cycle (`shape.py:178`); plain futures never appear. `RecursiveFuture.validate` checks declared cycles without executing or mutating (`traversal.py:108`); `cancellation_cause()` returns the nearest failed dependency exception across declared and returned edges or `None` (`node.py:499`). `GraphShape.render`/`to_dict` give deterministic text or data; `RecursiveFuture.graph()` returns the text (`shape.py:94`, `shape.py:128`, `node.py:219`); none executes or starts evaluation.

Extension hooks are `schedule_node`, `ensure_executor`, `submit_to_executor`, `resolve_arguments`, `execute`, `settle_exception`, and `settle_result`. `schedule_node` ensures the executor and calls `submit_to_executor`, settling dispatch failures. `submit_to_executor` defaults to `node.execute(node._epoch)` and settles once (`pool.py:224`); dispatch failure uses `settle_exception` (`pool.py:218`). `resolve_arguments` uses pool-resolved values and raw standalone results; `execute` runs inline with epoch guard, hooks, once-only settlement of exact body result (`node.py:595`); `run` resets evaluation state each call (`node.py:330`, `node.py:393`); settlement ignores stale epochs (`node.py:569`, `node.py:584`). Surface: (Futures public interface) `INFO-053`.
