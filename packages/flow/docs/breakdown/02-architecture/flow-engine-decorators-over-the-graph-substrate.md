---
id: INFO-011
type: info
title: Flow engine — graph value, executor service, and the run log
summary: Seven public names split a mutable FlowGraph from a FlowExecutor service over the futures library; run writes the executed truth
date: 2026-12-10
status: current
---

# Flow engine — graph value, executor service, and the run log

The flow layer (`sequence_extensions.flow`) is the audit-first engine on the futures library. Its public surface is exactly seven names: `@node`, `gather`, `FlowGraph`, `FlowNode`, `FlowExecutor`, `Run`, and `RunLog`. `IMP-040` owns the split; `futures.GraphFuture` and `GraphPool` stay a separate low-level package.

## Shape

- `@node` wraps a function with policy (`retries`, `retry_delay_seconds`, `timeout`, `auto_resolve`, `name`) and `.submit()`. Plain calls run inline; `.submit()` creates a `FlowNode` occurrence in the passed graph.
- `FlowGraph` owns nodes, edges, parameters, policy, `auto_resolve`, records, and the blocked frontier. Public members are `nodes`, `find`, `records`, `blocked`, `partial`.
- `FlowNode` is one occurrence by identity (`name`, `path`, `instance`) and exposes `params`, `policy`, `auto_resolve`, `value`, `provisional`, and `children`.
- `FlowExecutor` owns the default pool, the operations, and the cancellation contract. `pool=` or `process_workers=` select execution; a caller-owned pool is never closed.
- `construct(node, *args, plan=None, **kwargs)` runs the root body when `plan` is `None`, or loads/validates a `flow-plan/3` document and applies its scope and settings. `resolve(graph, node=None)` runs the `auto_resolve` frontier or one node's prerequisite closure and writes no log. `set_auto_resolve` marks only one node. `override`/`reset` target one identity (or root) and invalidate the subtree. `export` writes or returns the graph document. `run(graph, *, cancel=None)` executes everything, ignores `auto_resolve`, clears provisional values, and writes a complete log.
- `Run` carries `result`, `run_id`, `node`, `status` (`ok`/`error`/`cancelled`), `log`, `duration_ms`, `attempt`, `started`, `ended`, `error`, and `failed_nodes`. Failure raises the node's exception with `.run` attached; cancellation returns `status="cancelled"` without raising.
- `gather(value)` resolves the node handles inside a container and preserves its shape; it requires an active graph.
- Node attempts execute through `GraphFuture(..., process=..., timeout=..., retries=..., retry_delay=..., on_attempt=..., guard=...)`. The futures library owns retry, backoff, timeout, process kill, and attempt callbacks; flow owns identity, policy precedence, the run log, verdicts, dependency-cause derivation, plan/override/reset/export, and process child record replay. A generic `guard` hook rejects blocking on an incomplete future inside a body.

## Policy and parameters

- Policy precedence: explicit code override (`override(policy=...)`), then plan policy, then an `@node` keyword, then the built-in default. The log records the effective values and each field's source (`code`, `plan`, `node`, `builtin`).
- A code-bound parameter is read-only with its reason; an override naming it is refused before the run. A dependency-supplied parameter is read-only (`supplied by another step`); a parameter forwarded from another node's parameter remains settable.
- There is no global configuration and no run-options object: executor keywords are `pool`, `max_workers`, `process_workers`, `log`, `summary`, `fixed_clock`, and `name`. Option values never enter records; `fixed_clock` shapes the log.

## Semantics

- `fixed_clock` reference mode buffers records and flushes at close in canonical order with pinned id, timing, and worker; a fixed path is exclusive across threads and POSIX processes.
- `run` clears provisional values and recomputes every node; inspection values are never reused.
- Failures record a `skipped` row with `reason` `dependency failed` naming the nearest failed dependency, or `cancelled (run failed)` for run-cancelled pending work. `failed_nodes` lists non-root error/skipped paths, including fire-and-forget failures.
- Cancellation uses a caller-owned `threading.Event`; pending work is skipped, running bodies are not preempted in thread mode, child processes are stopped through `GraphFuture.cancel()`, late results do not enter the log, and the run record ends `cancelled` without raising.
- `blocked` pairs stopped nodes with unresolved dependencies; `children` is the forward complement over argument edges.
- Run-log records: `run_start`, one `node` record per attempt (`ok`, `error`, `timeout`, `cancelled`, or `skipped` at attempt 0), and `run_end`. A node record carries path, instance, attempt, parent attempt, dependencies, effective policy with sources, inputs, timing, worker, and result/error.
- Serialization: paths log path plus sha256; `summary=True` logs counts; cyclic/over-deep containers become markers; non-finite floats become typed markers; strict JSON (`allow_nan=False`) survives lone surrogates.
- Process mode runs each submitted attempt in a fresh `spawn` child; the child buffers its record and the run replays it before `run_end`; a timed-out child is killed and the parent writes its timeout record. Root body runs on the driver; process-mode fan-out is built in the parent.

## Reading the log

- `RunLog.records` reads a log; `RunLog.filter` selects by record/node/status/attempt/path; `RunLog.summarize` is the compact per-path account. All accept a path or record list.
- `RunLog` ships no comparison member; run and plan comparison are external on the plain JSON logs and documents.

## Accepted limits

- Drain waits for submitted work; a node that can hang needs `timeout=`.
- A thread a node body starts does not inherit the run context; calling `run` inside a node is rejected.
- `gather` accepts mappings and orderable tuple subclasses; a custom mapping resolves to a plain dict.
- Process workers cannot submit or return live futures; a script needs `if __name__ == "__main__":`.
- The fixed-clock cross-process lock uses POSIX `flock`; on Windows only the in-process lock applies.

## Owns
- The flow layer's public split, execution model, plan document, policy semantics, and run-log record kinds.

## Excludes
- The futures library: `futures.GraphFuture`, `GraphPool`, and `mechanics`.
- The use-case catalog: `INFO-010`.
- The node-body contract: `INFO-015`.
