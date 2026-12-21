---
id: INFO-061
type: info
title: Flow public members and executor operations
summary: Public members of FlowGraph, FlowExecutor, Run, and gather, occurrence metadata access, plus construct, resolve, override, export, and run
date: 2026-12-21
status: current
---

# Flow public members and executor operations

## Purpose

The engineer reading or changing the public API uses this node to see the members of each public type
and the executor operations; without it, graph state, run fields, and effects are guessed.

---

The public types and operations sit over the futures library; the six-name surface and layer split are
(Flow engine — graph value, executor service, and the run log) `INFO-011`.

- `@node` wraps a function with policy (`retries`, `retry_delay_seconds`, `timeout`, `save_payloads`, `auto_resolve`, `name`);
  calling it returns a fresh lazy `RecursiveFuture` handle and never executes the body or returns a value. Outside a graph the
  handle is a detached root; inside an active graph it registers and returns one occurrence. `.submit()` is a compatibility
  alias that requires an active graph, returns that occurrence's lazy future, and does not schedule work.
- `FlowGraph` owns nodes, edges, parameters, policy, `auto_resolve`, records, and the blocked frontier;
  public members are `nodes`, `find`, `records`, `blocked_frontier`, `has_unresolved_nodes`. `find` accepts a name or a future
  handle; `nodes` exposes private occurrence metadata records by identity (`name`, `path`, `instance`) with `params`, `policy`,
  `auto_resolve`, and `dependents`. Resolution state comes from each node's futures outcome (`GraphNodes.resolved_value`); metadata
  carries no values, provisional flags, or errors.
- `FlowExecutor` owns the default pool, operations, and cancellation contract; `pool=` or `process_workers=` select execution,
  and a caller-owned pool is never closed. Each occurrence owns one persistent `RecursiveFuture` created with real call args
  (thread wrapper preserving signature; picklable process `ProcessBody` exposing it), reused across resolve/run passes and never
  rebuilt. `run` submits the root future once to `RecursivePool`; every executed node is reachable through returned work,
  argument dependencies, or `gather`, and a dropped handle is an unexecuted occurrence. Futures owns graph scheduling,
  dependency and returned-work resolution, per-attempt timeout enforcement (that node's own body, with a fresh limit per
  retry, recording the attempt as `timeout`; returned or child-subworkflow work needs its own timeout), policy override, and downstream invalidation. Flow's
  `Pass` is an observer/runtime with no eager threads and no detached drain; `on_resolved` records resolved node outcomes with
  returned work followed, failure origins on those outcomes supply skip causes, and a cancellation watcher cancels occurrence
  futures and the evaluation.
- `construct(node, *args, plan=None, **kwargs)` returns a validated graph. A lazy future-handle root takes no extra args and
  yields a root-only graph when `auto_resolve=False` and expands the root body when `auto_resolve=True`; a bare `@node`
  function called with arguments remains the compatibility path that expands the root body. With `plan=`, it loads and validates
  a `flow-plan/3` document, binds root inputs, applies scope and settings, and syncs futures via `NodeFuture.sync`. It validates
  the declared graph with the public `validate` helper and occurrence `argument_deps()` before returning. `resolve(graph,
  node=None)` validates the graph and evaluates the `auto_resolve` frontier or target through
  `RecursivePool.submit(future)`, expanding lazy children through futures with the target's raw result kept pending by flow's resolve envelope; it returns a provisional snapshot
  dict mapping resolved `FlowNode` occurrences to values (explicit target: all complete nodes; frontier: nodes whose raw result has
  no returned references), stores nothing on nodes, and writes no log. `enable_auto_resolve` marks one node; `override`/`reset_overrides`
  target a future handle, uniquely matching `@node` function, or root and sync the occurrence future (futures invalidation; graph
  rebuild/prune metadata for dynamic descendants); `export_plan` writes or returns
  the document; `run(graph, *, cancel=None)` validates the graph, evaluates lazily as bodies register child handles, runs only returned/argument/gather-reachable work, ignores
  `auto_resolve`, clears each occurrence's persistent-future state, and writes a complete log. A declared cycle raises `CycleError` before execution.
- `Run` carries `result`, `run_id`, `node`, `status` (`ok`/`error`/`cancelled`), `log`, `duration_ms`, `attempt`, `started`, `ended`,
  `error`, and `failed_nodes`; `result` is the root's actual final value after returned work resolves; failure raises the
  node's exception with `.run` attached, and cancellation returns `status="cancelled"` without raising.
- `gather(value)` resolves handles inside a container and preserves its shape; it creates a future-backed gather occurrence with
  template and dependency metadata, requires an active graph, and stays transparent in plans (`kind: "gather"`, empty `params`)
  and run logs (no node records).
- Occurrences build persistent `RecursiveFuture(..., process=..., timeout=..., retries=..., retry_delay=..., on_attempt=...,
  on_resolved=..., guard=...)` instances; gather uses `AttemptExecution.collect_unwrapped` with `process=False`. Futures owns retry, backoff,
  per-attempt timeout, process kill, attempt and resolved callbacks, scheduling, dependency and returned-work resolution, policy override, and downstream
  invalidation, plus the public surfaces flow calls (`run()`/`result()`, `validate`, `RecursivePool.submit`
  returning an `Evaluation`). Flow owns audit, policy precedence, plan, run log, identity, process envelope, occurrence metadata,
  override/reset/export, resolved-outcome recording through `on_resolved`, failure-cause resolution in `Finalize.dependency_error_for_node`, and process child
  record replay. Run/finalize writes no values or errors onto occurrence metadata; `Run.result`, run-log node records, and
  `failed_nodes` are unchanged. A generic `guard` hook rejects blocking on an incomplete future inside a body.
