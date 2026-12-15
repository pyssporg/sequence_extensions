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

The engineer reading or changing the public API uses this node to see the members of each public type and the executor operations; without it, graph state, run fields, and operation effects are guessed from names.

---

The public types and operations sit over the futures library; the seven-name
surface and layer split are (Flow engine — graph value, executor service, and
the run log) `INFO-011`.

- `@node` wraps a function with policy (`retries`, `retry_delay_seconds`,
  `timeout`, `auto_resolve`, `name`) and `.submit()`. Plain calls run inline;
  `.submit()` creates a `FlowNode` occurrence in the passed graph.
- `FlowGraph` owns nodes, edges, parameters, policy, `auto_resolve`, records,
  and the blocked frontier. Public members are `nodes`, `find`, `records`,
  `blocked`, `partial`.
- `FlowNode` is one occurrence by identity (`name`, `path`, `instance`) and
  exposes `params`, `policy`, `auto_resolve`, `value`, `provisional`, and
  `children`.
- `FlowExecutor` owns the default pool, the operations, and the cancellation
  contract. `pool=` or `process_workers=` select execution; a caller-owned pool
  is never closed.
- `construct(node, *args, plan=None, **kwargs)` runs the root body when `plan`
  is `None`, or loads/validates a `flow-plan/3` document and applies its scope
  and settings. `resolve(graph, node=None)` runs the `auto_resolve` frontier or
  one node's prerequisite closure and writes no log. `set_auto_resolve` marks
  only one node. `override`/`reset` target one identity (or root) and invalidate
  the subtree. `export` writes or returns the graph document. `run(graph, *,
  cancel=None)` executes everything, ignores `auto_resolve`, clears provisional
  values, and writes a complete log.
- `Run` carries `result`, `run_id`, `node`, `status` (`ok`/`error`/`cancelled`),
  `log`, `duration_ms`, `attempt`, `started`, `ended`, `error`, and
  `failed_nodes`. Failure raises the node's exception with `.run` attached;
  cancellation returns `status="cancelled"` without raising.
- `gather(value)` resolves the node handles inside a container and preserves its
  shape; it requires an active graph.
- Node attempts execute through `GraphFuture(..., process=..., timeout=...,
  retries=..., retry_delay=..., on_attempt=..., guard=...)`. The futures library
  owns retry, backoff, timeout, process kill, and attempt callbacks; flow owns
  identity, policy precedence, the run log, verdicts, dependency-cause
  derivation, plan/override/reset/export, and process child record replay. A
  generic `guard` hook rejects blocking on an incomplete future inside a body.
