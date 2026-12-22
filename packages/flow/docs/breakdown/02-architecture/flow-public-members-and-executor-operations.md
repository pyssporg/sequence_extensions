---
id: INFO-061
type: info
title: Flow public members and executor operations
summary: Public members of FlowGraph, FlowExecutor, Run, and gather, occurrence metadata access, plus construct, resolve, override, export, and run
date: 2026-12-22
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
  handle is a detached root; inside an active graph it registers and returns one occurrence. A node body returns
  its raw result; returned futures must be direct or explicit `gather(...)`/futures `unpack(iterable)`, and bare containers are
  opaque and not followed.
- `FlowGraph` owns occurrence nodes, parameters, policy, `auto_resolve`, records, and the blocked frontier; the futures graph remains the owner of graph shape, edges, and outcomes, while flow keeps the occurrence map and metadata;
  public members are `nodes`, `find`, `records`, `blocked_frontier`, `has_unresolved_nodes`. `find` accepts a name or a future
  handle; `nodes` exposes private occurrence metadata records by identity (`name`, `path`, `instance`) with `params`, `policy`,
  `auto_resolve`, and `dependents`. Resolution state comes from each node's futures outcome (`GraphNodes.resolved_value`); metadata
  carries no values, provisional flags, or errors. `dependents` maps `GraphShape` declared/recorded-returned edges into occurrence
  order and adds only pending direct returns discovered by raw construction.
- `FlowExecutor` owns the default pool, operations, and cancellation contract; `pool=` or `process_workers=` select execution,
  and a caller-owned pool is never closed. Each occurrence reuses one persistent `RecursiveFuture` created with real call args
  (thread wrapper preserving signature; picklable process `ProcessBody` exposing it). `run` submits the root future once;
  only returned-work, argument, or gather-reachable nodes execute. Futures owns scheduling, dependency and returned-work
  resolution, attempt execution and timeout, policy override, and downstream invalidation. `Pass` observes runtime without
  eager threads or detached drain. `GraphNodes` is the single transient audit projection over futures outcomes/origins and
  returned dependencies; `Finalize` consumes it for records, verdict, and process replay rather than walking causes again.
  The cancellation watcher delegates the run-owned `Evaluation` under (Flow run semantics and the run log) `INFO-059`; flow performs no occurrence fan-out.
- `lazy_root(node, *args, plan=None, **kwargs)` returns a detached lazy root handle; with `plan=` it takes no extra arguments,
  loads and validates the `flow-plan/3` document, and binds root inputs from it. `construct(handle, plan=None, expand=False)`
  accepts only a detached lazy root handle, yields a root-only graph when the root's `auto_resolve=False` and `expand=False`,
  and expands the root body when `auto_resolve=True` or `expand=True`. Raw direct expansion passes pending handles unchanged,
  propagates `BaseException` unchanged, and keeps only a direct returned occurrence in construction-only
  `_construct_return_refs`; graph invalidation clears that snapshot, and runtime returned edges remain futures-owned. With
  `plan=`, it loads and validates the document, binds root inputs, applies scope and settings, and syncs futures via
  `NodeFuture.sync`. It validates the declared graph with the public `validate` helper and occurrence `argument_deps()` before
  returning. `resolve(graph, node=None)` validates the graph and evaluates the `auto_resolve` frontier or target lazily via
  direct `RecursiveFuture.run()` on occurrence futures after resolving argument dependencies, falling back to one
  `RecursivePool.submit(future)` evaluation when a dependency's raw result is a returned future so futures resolves that
  dependency's returned work; the target's own returned work stays pending. It returns a provisional snapshot dict mapping
  resolved `FlowNode` occurrences to values derived from graph futures outcomes (explicit target: all complete nodes; frontier:
  complete nodes without pending returned work), stores nothing on nodes, writes no log, and has no resolve-result envelope.
  `enable_auto_resolve` marks one node; `override`/`reset_overrides` target a future handle, `FlowNode`, or root and sync the
  occurrence future (futures invalidation; graph rebuild/prune metadata for dynamic descendants); `export_plan` writes or returns
  the document; `run(graph, *, cancel=None)` validates the graph, evaluates lazily as bodies register child handles, runs only returned/argument/gather-reachable work, ignores
  `auto_resolve`, clears each occurrence's persistent-future state, and writes a complete log. A declared cycle raises `CycleError` before execution.
- `Run` carries `result`, `run_id`, `node`, `status` (`ok`/`error`/`cancelled`), `log`, `duration_ms`, `attempt`, `started`, `ended`,
  `error`, and `failed_nodes`; `result` is the root's actual final value after returned work resolves; failure raises the
  node's exception with `.run` attached, and accepted cancellation returns `status="cancelled"` without raising; verdict, root-result, and rerun rules belong to `INFO-059`.
- `gather(value)` resolves handles inside a container and preserves its shape; it creates a future-backed gather occurrence with
  template and dependency metadata, requires an active graph, and stays transparent in plans (`kind: "gather"`, empty `params`)
  and run logs (no node records).
- Occurrences build persistent `RecursiveFuture(..., process=..., timeout=..., retries=..., retry_delay=..., on_attempt=...,
  guard=...)` instances; gather uses `AttemptExecution.collect_unwrapped` with `process=False`. Flow calls only public futures
  surfaces: `run()`/`result()`/`exception()`, `arguments`, `describe_parameters`/`describe_call`, `AttemptPolicy`,
  `RecursiveGraph.shape()`, `validate`, and `RecursivePool.submit`. Flow owns audit, sparse policy precedence, resolved
  invocation propagation, plan, log, identity, process envelope/replay, occurrence metadata, and override/reset/export.
  Pending record ordinals come from callbacks; in-body parent identity and returned-work aggregate duration remain flow-owned. Run/finalize stores no outcome on occurrence metadata. A generic `guard` hook rejects blocking on an incomplete future inside a body.
