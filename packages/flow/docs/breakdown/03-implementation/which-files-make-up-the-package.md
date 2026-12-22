---
id: INFO-055
type: info
title: Which files make up the package
summary: File map of flow core, graph/executor, configuration, planning, schema, distribution, tests, and docs; execution and recording modules are in the companion map
date: 2026-12-22
status: current
---

# Which files make up the package

## Purpose

The engineer locating a flow behaviour uses this node to find the module that owns it; without
it, changes land in the wrong private package or duplicate a role across modules.

---

The flow distribution owns one import package at `packages/flow/src/sequence_extensions/flow/`,
the schemas beside it, and the tests and docs beside the package.

- `__init__.py` is the public surface: exactly `node`, `gather`, `FlowGraph`, `FlowExecutor`, `Run`, `RunLog`.
- `packages/flow/src/sequence_extensions/flow/_internal/graph.py:103` defines private `FlowNode` occurrence metadata and (`:282`) `FlowGraph` (nodes, find, records, `blocked_frontier`/`has_unresolved_nodes`, identity lookup, `argument_deps`, policy resolution, invalidation/pruning metadata, `dependents`, persistent `_future`); `GraphNodes` (`:16`; `outcome`, `resolved_value`, `ordered_occurrences`, `reachable_occurrences`) is the single transient audit projection over public futures state. `dependents` maps `GraphShape` edges into occurrence order and adds only pending construction-time direct returns; `FlowGraph.invalidate` clears every `_construct_return_refs` snapshot.
- `packages/flow/src/sequence_extensions/flow/_internal/occurrences.py:12` maps future handles to occurrence metadata (`register_occurrence`, `occurrence_of`).
- `packages/flow/src/sequence_extensions/flow/_internal/params.py:15` defines `ParamSpec` and (`:64`) `Params` (`parent_param_value_ids`, `build_param_specs`, `build_root_specs`, `runtime_args_map`, `resubmit`, `_declared_policy`), deriving specs and resolved invocation values from futures `RecursiveFuture.describe_call` without layout, bound-argument, or execution-call builders.
- `packages/flow/src/sequence_extensions/flow/_internal/executor.py:29` defines `FlowExecutor` (the graph operations), `Run`, lazy_root/construct/resolve/enable_auto_resolve/override/reset_overrides/export_plan/run, declared-graph validation through the public `validate` helper at the end of `construct` and on entry to `resolve`/`run` (`CycleError`), and plan load/export; `lazy_root` returns a detached lazy future-handle root (binding root inputs from a plan when given) and `construct(handle, plan=None, expand=False)` accepts only that handle (root-only when `auto_resolve=False` and `expand=False`, body expanded when `auto_resolve=True` or `expand=True`). Raw direct expansion passes pending handles unchanged, propagates `BaseException` unchanged, and records only a direct returned occurrence in construction-only `_construct_return_refs`; no futures evaluation owns that construction result. Resolve and run dispatch through sessions, which own lazy-child expansion; resolve evaluates needed occurrence futures lazily with direct `RecursiveFuture.run()` after their argument dependencies resolve, falling back to one `RecursivePool.submit(future)` evaluation when a dependency's raw result is a returned future so futures resolves that dependency's returned work, keeps the target's own returned work pending, and returns a provisional snapshot derived from graph futures outcomes (no resolve-result envelope), while run clears persistent future state, submits the root future once, owns the run log lifecycle from futures callbacks, cancellation watcher, and finalization.
- `packages/flow/src/sequence_extensions/flow/_internal/config/options.py:12` holds internal `Unset` (`get_unset` alias), defaults, and `OptionChecks`; node attempt defaults and runtime validation delegate to futures `AttemptPolicy`, while `save_payloads` validation remains flow-owned.
- `packages/flow/src/sequence_extensions/flow/_internal/config/context.py:12` holds `FlowContext`, the execution `ContextVar`, and `Context` (`frame_scope`, `execution_scope`, accessors, worker/body markers).
- `packages/flow/src/sequence_extensions/flow/_internal/planning/document.py:30` defines `PlanDocument`, which builds, validates, loads, decodes, and writes `flow-plan/3` documents.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/binding.py:11` defines `PlanBinding`, which validates a plan against the root signature and reachable node functions, binds root inputs, and stores per-identity plan entries.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/schema.py:26` defines `PlanSchema` (`plan_schema` alias), which builds the draft 2020-12 schema from plain data.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/resolution.py:30` defines `NodeResolver`, which applies plan entries and syncs futures, builds detached root handles and registers or resubmits occurrence nodes, creates gather-kind nodes with template/dependency metadata, and handles overrides/reset with `NodeFuture.sync`.
- `packages/flow/src/sequence_extensions/schemas/flow-plan-3.schema.json:1` is the checked-in normative schema, shipped as package data.

Execution helpers and recording modules are (Execution and recording modules) `INFO-063`.

The distribution is `sequence-extensions-engine`, declared in
`packages/flow/pyproject.toml:6`; tests live in `packages/flow/tests/`, docs in
`packages/flow/docs/`, and the schema travels as package data under `sequence_extensions.schemas`.
