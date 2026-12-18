---
id: INFO-061
type: info
title: Flow public members and executor operations
summary: Public members of FlowGraph, FlowNode, FlowExecutor, Run, and gather, plus construct, resolve, override, export, and run
date: 2026-12-15
status: current
---

# Flow public members and executor operations

## Purpose

The engineer reading or changing the public API uses this node to see the members of each public type
and the executor operations; without it, graph state, run fields, and effects are guessed.

---

The public types and operations sit over the futures library; the seven-name surface and layer split are
(Flow engine — graph value, executor service, and the run log) `INFO-011`.

- `@node` wraps a function with policy (`retries`, `retry_delay_seconds`, `timeout`, `auto_resolve`, `name`) and
  `.submit()`; plain calls run inline and `.submit()` creates a `FlowNode` occurrence in the passed graph.
- `FlowGraph` owns nodes, edges, parameters, policy, `auto_resolve`, records, and the blocked frontier;
  public members are `nodes`, `find`, `records`, `blocked_frontier`, `has_unresolved_nodes`.
- `FlowNode` is one occurrence by identity (`name`, `path`, `instance`), with `params`, `policy`, `auto_resolve`, `value`, `provisional`, `dependents`.
- `FlowExecutor` owns the default pool, operations, and cancellation contract; `pool=` or `process_workers=`
  select execution, and a caller-owned pool is never closed.
- `construct(node, *args, plan=None, **kwargs)` runs the root body when `plan` is `None`, or loads and validates a
  `flow-plan/3` document and applies its scope and settings; it validates the declared graph with public
  `GraphFuture.validate` and `FlowNode.argument_deps()` before returning. `resolve(graph, node=None)` validates the graph
  and runs the `auto_resolve` frontier or one node's prerequisite closure with no log; `enable_auto_resolve` marks one node;
  `override`/`reset_overrides` target one identity (or root) and invalidate the subtree; `export_plan` writes or returns the
  document; `run(graph, *, cancel=None)` validates the graph, executes everything, ignores `auto_resolve`, clears
  provisional values, and writes a complete log. A declared cycle raises `CycleError` before any node executes.
- `Run` carries `result`, `run_id`, `node`, `status` (`ok`/`error`/`cancelled`), `log`, `duration_ms`, `attempt`, `started`, `ended`,
  `error`, and `failed_nodes`; failure raises the node's exception with `.run` attached, and cancellation returns `status="cancelled"` without raising.
- `gather(value)` resolves node handles inside a container and preserves its shape; it requires an active graph.
- Node attempts execute through `GraphFuture(..., process=..., timeout=..., retries=..., retry_delay=..., on_attempt=..., guard=...)`.
  The futures library owns retry, backoff, timeout, process kill, attempt callbacks, and the public `GraphFuture` seams flow calls
  (`validate`, `execute()`/`result()`, `settle_exception()`, `cancellation_cause()`); flow owns identity, policy precedence, the run log,
  verdicts, FlowNode/gather/final_errors cause resolution in `Finalize.dependency_error_for_node`, plan/override/reset/export, and
  process child record replay. A generic `guard` hook rejects blocking on an incomplete future inside a body.
