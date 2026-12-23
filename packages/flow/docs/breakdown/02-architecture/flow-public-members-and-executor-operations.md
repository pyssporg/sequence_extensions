---
id: INFO-061
type: info
title: Flow public members and executor operations
summary: Public graph and executor members, unvalidated display restore, code-synchronized Resolve and expansion, fresh Execute, and run results
date: 2026-12-22
status: current
---

# Flow public members and executor operations

## Purpose

The engineer reading or changing the public API uses this node to see each public member and operation; without it, display state, synchronization effects, and execution truth are guessed.

---

The public types and operations sit over the futures library; the six-name surface and layer split are (Flow engine — graph value, executor service, and the run log) `INFO-011`.

- `@node` wraps a function with retry, backoff, timeout, payload, `auto_resolve`, and name policy. Calling it returns a fresh lazy `RecursiveFuture` handle and never executes the body. Outside a graph the handle is a detached root; inside an active graph it registers one occurrence. Returned futures must be direct or explicit `gather(...)` or futures `unpack(iterable)`; bare containers are opaque.
- `FlowGraph` exposes `nodes`, `find`, `records`, `blocked_frontier`, and `has_unresolved_nodes`. `find` accepts a name or future handle with optional path and instance. Occurrence metadata carries identity, `params`, `policy`, `auto_resolve`, and `dependents`, never values or errors. Resolution state comes from futures outcomes through `GraphNodes.resolved_value`.
- `FlowExecutor` owns its default pool and graph operations. A caller-owned `pool=` is never closed. Futures owns scheduling, dependency and returned-work resolution, attempts, timeout, policy override, and invalidation. Only returned-work, argument, or gather-reachable occurrences execute.
- `lazy_root(node, *args, plan=None, **kwargs)` returns a detached root and binds plan inputs when given. Fresh `construct(handle, plan=None, expand=False)` defaults to root-only; `expand=True` composes the root only when effective root `auto_resolve` is true. V4 construction reproduces saved overrides and exploration for unvalidated display with zero node-body calls. Its `expand=True` synchronizes current code before effective-auto expansion. Non-v4 markers fail before any body.
- `resolve(graph, node=None)` synchronizes restored documents from current code, then resolves effective `auto_resolve` or one selected target. Saved composers are re-evaluated only when required for that target; required tasks run without a log and provisional snapshots stay outside the document. `enable_auto_resolve` records explicit intent. `override` and `reset_overrides` target exact identities and edit authoritative inputs or overrides; current code, not cached `read_only`, `reason`, or value equality, decides code-wins during synchronization.
- `export_plan` always returns or writes current v4 override-and-exploration data. Export after Resolve or Execute is a synchronized view, not executable effective state, and contains no provisional outcomes. The document contract is (Flow-plan/4 is the only plan wire contract) `INFO-049`.
- `run(graph, *, cancel=None)` synchronizes restored documents from current code before execution, then ignores `auto_resolve`, executes all reachable work fresh, and writes a complete log. Stale identities and unconsumed Execute overrides fail. A failure may carry the actual partial view as `exc.plan`; it never converts that view into execution authority. Cancellation delegates only the run-owned `Evaluation` under (Flow run semantics and the run log) `INFO-059`.
- `Run` carries `result`, `run_id`, `node`, `status`, `log`, `duration_ms`, `attempt`, `started`, `ended`, `error`, and `failed_nodes`. `result` is the root's final value after returned work resolves. Failure raises with `.run` attached; accepted cancellation returns `status="cancelled"`.
- `gather(value)` resolves handles inside a container and preserves its shape. It creates a future-backed gather occurrence with template and dependency metadata, requires an active graph, appears in cached plan data with empty `params`, and writes no node record.

A declared cycle raises `CycleError` before execution. Every operation validates the declared graph, and one graph admits one active run. Internal module ownership stays in (Engine internal components) `INFO-054`; this node owns the public contract rather than those implementation seams.
