---
id: IMP-055
type: imp
title: Flow as a run layer over the futures graph
summary: Flow reuses futures for graph scheduling, policy override, and downstream invalidation; flow keeps audit, plan, identity, and adapters
date: 2026-12-21
status: selected
---

# Flow as a run layer over the futures graph

## Purpose

The maintainer deciding how the flow engine is rebuilt uses this item to bound the split between flow and futures; without it, flow keeps reimplementing scheduling that futures already owns.

---

`flow` currently owns graph scheduling, dependency ordering, completion tracking, returned-work substitution, and failure-cause walking around per-node `RecursiveFuture` instances (`packages/flow/src/sequence_extensions/flow/_internal/execution/pass_engine.py:81`, `packages/flow/src/sequence_extensions/flow/_internal/execution/bridge.py:58`, `packages/flow/src/sequence_extensions/flow/_internal/execution/session.py:68`, `packages/flow/src/sequence_extensions/flow/_internal/execution/finalize.py:16`, and `packages/flow/src/sequence_extensions/flow/_internal/graph.py:83`). Dependencies reach futures as flow-owned completion bridges, so `RecursivePool` never resolves the graph as a graph. This contradicts the intent leaf's division that `futures` resolves the order while `flow` adds the run around it (`packages/flow/docs/breakdown/00-intent/why-flow-exists.md:19-22`) and leaves the engine with two graph models and two resolution loops.

The target split moves the substrate down:

- `futures` owns lazy dependency handles, call argument binding and input override/reset, declared and returned-work edges, graph traversal and validation, bounded evaluation, per-step policy with override after construction, and downstream invalidation when a step's inputs or policy change.
- `flow` owns occurrence identity, the plan-facing parameter surface (specs, defaults, read-only/settable rules, plan entries), policy precedence, `auto_resolve` inspection frontier, `gather`, `Run` and verdict, JSON-lines run log with payload sidecars and fixed-clock ordering, cancellation adapter, process child record envelope, and `flow-plan/3` import/export.

Parameter introspection comes from futures; flow derives the plan surface from futures arguments instead of re-inspecting signatures and rebuilding calls in `params.py`.

A node call returns a `RecursiveFuture` directly, so the public `FlowNode` can be dropped and flow occurrence metadata lives in a side table keyed by future; a thin wrapper stays only if a needed lookup cannot sit beside the future. Policy override after construction lets a loaded plan bind policy without rebuilding node futures, and downstream invalidation follows from that override instead of a flow-owned reverse-dependency walk. The public API is open to alteration after the internals settle; `flow-plan/3`, schema-4 log, and runner/GUI consumers define the compatibility baseline for the first cut.

The failure condition is that the rewritten flow still owns dependency ordering, completion bridging, or returned-work resolution; the change then moved a wrapper without moving the substrate. Fewer scheduler lines in flow is a useful sign, not the acceptance test.

Acceptance: a flow graph is one `RecursiveFuture` dependency graph resolved by one `RecursivePool.submit`/`result` evaluation; futures owns argument binding, input override/reset, policy override, and downstream outcome clearing; flow derives its plan parameter surface from futures arguments without duplicating signature binding or call-layout logic; flow passes real futures as dependency arguments and drops public `FlowNode` (or keeps it private metadata only); and the existing flow contracts pass while the flow-owned scheduler modules are removed or reduced to thin observers.
