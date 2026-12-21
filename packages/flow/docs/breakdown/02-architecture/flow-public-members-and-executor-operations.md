---
id: INFO-061
type: info
title: Flow public members and executor operations
summary: Public members of FlowGraph, FlowNode, FlowExecutor, Run, and gather, plus construct, resolve, override, export, and run
date: 2026-12-21
status: current
---

# Flow public members and executor operations

## Purpose

The engineer reading or changing the public API uses this node to see the members of each public type
and the executor operations; without it, graph state, run fields, and effects are guessed.

---

The public types and operations sit over the futures library; the seven-name surface and layer split are
(Flow engine — graph value, executor service, and the run log) `INFO-011`.

- `@node` wraps a function with policy (`retries`, `retry_delay_seconds`, `timeout`, `save_payloads`, `auto_resolve`, `name`);
  calling it returns a fresh lazy `FlowNode` handle and never executes the body or returns a value. Outside a graph the handle
  is a detached root; inside an active graph it registers and returns one occurrence. `.submit()` is a compatibility alias
  that requires an active graph and returns that occurrence.
- `FlowGraph` owns nodes, edges, parameters, policy, `auto_resolve`, records, and the blocked frontier;
  public members are `nodes`, `find`, `records`, `blocked_frontier`, `has_unresolved_nodes`.
- `FlowNode` is one occurrence by identity (`name`, `path`, `instance`), with `params`, `policy`, `auto_resolve`, `value`, `provisional`, `dependents`, and `result` (reading the flow-private bridge completion during a run).
- `FlowExecutor` owns the default pool, operations, and cancellation contract; `pool=` or `process_workers=`
  select execution, and a caller-owned pool is never closed. Each node occurrence owns one persistent
  `RecursiveFuture`, reused across resolve/run passes and rebuilt only when its function, process flag, or
  effective policy changes; the executor submits that future through `RecursivePool.submit` and observes the
  returned public `Evaluation` through a flow-private completion bridge (mirrored via
  `Evaluation.add_done_callback`) for values, errors, cancellation, and cause resolution; the executor run loop
  waits on completion-condition changes, and cancellation notifies that condition.
- `construct(node, *args, plan=None, **kwargs)` returns a validated graph. A lazy `FlowNode` root yields a root-only graph
  when `auto_resolve=False` and expands the root body when `auto_resolve=True`; a bare `@node` function called with arguments
  remains the compatibility path that expands the root body. With `plan=`, it loads and validates a `flow-plan/3` document
  and applies its scope and settings. It validates the declared graph with the public `validate` helper and
  `FlowNode.argument_deps()` before returning. `resolve(graph, node=None)` validates the graph and runs the
  `auto_resolve` frontier or expands/materializes one node's lazy children, settling returned handles one level at a time,
  with no log, recursively resolving unvalued or stale argument dependencies first; `enable_auto_resolve` marks one node;
  `override`/`reset_overrides` target one identity (or root) and invalidate the subtree; `export_plan` writes or returns the
  document; `run(graph, *, cancel=None)` validates the graph, evaluates lazily as bodies register child handles, ignores
  `auto_resolve`, clears provisional values, and writes a complete log. A declared cycle raises `CycleError` before the
  declared nodes are evaluated.
- `Run` carries `result`, `run_id`, `node`, `status` (`ok`/`error`/`cancelled`), `log`, `duration_ms`, `attempt`, `started`, `ended`,
  `error`, and `failed_nodes`; `result` is the root's actual final value after returned work resolves; failure raises the
  node's exception with `.run` attached, and cancellation returns `status="cancelled"` without raising.
- `gather(value)` resolves node handles inside a container and preserves its shape; it creates a future-backed
  gather node with template and dependency metadata, requires an active graph, and stays transparent in plans
  (`kind: "gather"`, empty `params`) and run logs (no node records).
- Node occurrences build persistent `RecursiveFuture(..., process=..., timeout=..., retries=..., retry_delay=...,
  on_attempt=..., guard=...)` instances; gather uses `AttemptExecution.collect_unwrapped` with `process=False`.
  The futures library owns retry, backoff, timeout, process kill, attempt callbacks, and the public surfaces flow calls
  (`run()`/`result()`, `failure_origin`, `validate`, `RecursivePool.submit` returning an `Evaluation` with `done`/`cancelled`/
  `result`/`exception`/`add_done_callback`/`cancel`); flow owns identity, policy precedence, DAG scheduling, the run log,
  verdicts, its private completion bridge/tracker, completion-based FlowNode/gather/final_errors cause resolution in
  `Finalize.dependency_error_for_node`, plan/override/reset/export, and process child record replay. A generic `guard` hook
  rejects blocking on an incomplete future inside a body.
