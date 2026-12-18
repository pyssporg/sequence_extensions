---
id: INFO-052
type: info
title: Futures library mechanics
summary: The dependency-graph facet — event-driven bounded-pool scheduling, unowned nodes, submit/result and single-flight, lazy revision-driven re-evaluation, scoped cancellation, chaining, cycle detection, and shape snapshots — beside a bounded child-process attempt
date: 2026-12-17
status: current
---

# Futures library mechanics

## Purpose

The engineer extending or debugging the futures library uses this node to see what its dependency-graph facet guarantees; without it, scheduling, lifetime, and chaining facts scatter across the reference and the source.

---

The dependency-graph facet is `node.py` (one DAG node and its graph helpers), `pool.py` (bounded evaluator), `shape.py` (read-only shape snapshot), the private scheduling module (`PoolScheduling`: evaluation start and single-flight, callback wiring, returned-future transient scheduling, revision-change detection, selective re-evaluation), and `packages/futures/src/sequence_extensions/futures/_internal/traversal.py:1` (`Traversal`: post-order walk, cycle detection, and non-executing validation); the package root re-exports seven public names (`packages/futures/src/sequence_extensions/futures/__init__.py:1`). `GraphFuture` owns declared structure, dependency inspection, argument resolution, execution (`execute`), settlement, cause (`cancellation_cause`), `override`, `reset_override`, and `graph()`; `GraphPool` owns scheduler wiring, executors, evaluation results, cancellation of work it scheduled, and `shutdown_live_pools` (`pool.py:42`). Nodes are unclaimed and carry no ownership or freeze state. Scheduling is event-driven: `PoolScheduling` attaches one done-callback per pending dependency and re-checks when dependencies finish. A node whose dependency failed or was cancelled is never submitted: its future is cancelled, its body never runs, and cancellation reaches its dependents (`packages/futures/src/sequence_extensions/futures/node.py:412`). A bounded `ThreadPoolExecutor` caps concurrency, `max_workers` defaults to 16, and the executor is created on first dispatch (`pool.py:49`, `pool.py:77`); pools used without `with` shut down at exit through the weak-set atexit hook (`pool.py:16`, `pool.py:222`).

| Concern | Guarantee |
| --- | --- |
| Submit vs result | `submit` starts or joins evaluation; `result` waits |
| Cancellation | `__exit__` cancels this pool's pending work (`pool.py:96`) |
| Dependency failure | Dependent cancelled; transitive (`node.py:412`) |
| Ownership | None; nodes unclaimed; two pools may submit one graph |
| Override/reset | Arguments and revision; lazy selective re-evaluation |
| Returned future | Transient scheduling in same pool; no pool raises |
| Idempotence | Repeat submit/result on unchanged graph returns cache |
| Chaining | Returned future scheduled and forwarded |
| Cycles | DFS back-edge raises `CycleError` (`traversal.py:36`) |
| Shape | Declared dependencies plus last returned edge; read-only |
| Direction | No sibling import or dependency; see architecture document |

Override and per-name reset match callable parameter names through `Arguments.merge_named` and `Arguments.reset_named` (`node.py:274`, `packages/futures/src/sequence_extensions/futures/_internal/arguments.py:1`). They mutate only stored arguments and dependencies and bump the node's revision; they are independent of pools, execution state, runs, and futures, work at any time, and reject an invalid or reserved name with `TypeError` before mutation. A running attempt finishes with its start-time snapshot and result. The next evaluation detects the revision change and re-runs the changed target plus downstream dependents selectively, while settled upstream nodes are reused. A reset restores an explicit construction input or function default and detaches a future dependency edge; removing an active override counts as a change. Legacy wholesale `override_arguments` and `reset_arguments` work at any time and follow the same lazy path. Stale callbacks, execution, settlement, and chaining from an earlier revision cannot settle the new result (`packages/futures/src/sequence_extensions/futures/_internal/chaining.py:21`).

`submit(graph_future)` starts or ensures evaluation from the current state, returns the root settlement future, and never raises a settled node's own exception; `result` waits and replays the outcome. Nodes are not claimed: repeat `submit`/`result` on an unchanged graph returns the cached result, two pools may submit the same graph without ownership errors, and single-flight joins the current evaluation. A closed pool leaves work cancelled. A returned `GraphFuture` is scheduled transiently in the same pool without bind or ownership; a standalone return without a pool raises plain `RuntimeError`. Shape inspection, `GraphShape.snapshot`, walks declared dependencies plus the last returned edge and raises `CycleError` on a cycle (`shape.py:170`). `GraphFuture.validate` checks cycles without executing or mutating (`traversal.py:108`); `cancellation_cause()` returns the nearest failed dependency exception or `None` (`node.py:472`). `GraphShape.render`/`to_dict` give deterministic text or dataflow data and `GraphFuture.graph()` returns the text (`shape.py:94`, `shape.py:128`, `node.py:218`); none executes or starts an evaluation.

Extension hooks are `schedule_node`, `ensure_executor`, `submit_to_executor`, `resolve_arguments`, `execute`, `settle_exception`, and `settle_result`. `schedule_node` ensures the executor and delegates to `submit_to_executor`, settling dispatch failures. `submit_to_executor` defaults to `node.execute(node._epoch)` and settles once (`pool.py:219`); dispatch failure uses `settle_exception` (`pool.py:205`). `execute` runs inline with epoch guard, hooks, and once-only settlement (`node.py:550`); settlement ignores stale epochs (`node.py:519`, `node.py:534`). Surface: (Futures public interface) `INFO-053`.
