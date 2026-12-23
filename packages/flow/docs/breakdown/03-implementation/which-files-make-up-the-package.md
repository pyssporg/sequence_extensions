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
- `packages/flow/src/sequence_extensions/flow/_internal/executor.py:30` defines `FlowExecutor` and its graph operations. Fresh `construct` defaults to root-only and uses effective root `auto_resolve` when `expand=True`; v4 construction restores unvalidated display data and optionally synchronizes current code for expansion. `resolve` synchronizes saved exploration before required work, and `run` synchronizes before fresh execution.
- `packages/flow/src/sequence_extensions/flow/_internal/config/options.py:12` holds internal `Unset` (`get_unset` alias), defaults, and `OptionChecks`; node attempt defaults and runtime validation delegate to futures `AttemptPolicy`, while `save_payloads` validation remains flow-owned.
- `packages/flow/src/sequence_extensions/flow/_internal/config/context.py:12` holds `FlowContext`, the execution `ContextVar`, and `Context` (`frame_scope`, `execution_scope`, accessors, worker/body markers).
- `packages/flow/src/sequence_extensions/flow/_internal/planning/document.py:1` defines `PlanDocument` for current-only JSON I/O, schema validation, and decoding.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/structural.py:136` defines `StructuralPlanDocument` for deterministic v4 build, validation, and decoding; `ValueCodec` (`:26`) owns lossless typed values and unsupported-value failures.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/binding.py:15` defines `RootBinding` for root signatures and inputs; `StructuralBinding` (`:208`) restores saved display exploration and synchronizes fresh execution from current code.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/schema.py:1` defines only the current v4 key constants.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/resolution.py:30` defines `NodeResolver`, which applies plan entries and syncs futures, builds detached root handles and registers or resubmits occurrence nodes, creates gather-kind nodes with template/dependency metadata, and handles overrides/reset with `NodeFuture.sync`.
- `packages/flow/src/sequence_extensions/schemas/flow-plan-4.schema.json:1` is the only checked-in normative schema and ships as package data.

Execution helpers and recording modules are (Execution and recording modules) `INFO-063`.

The distribution is `sequence-extensions-engine`, declared in
`packages/flow/pyproject.toml:6`; tests live in `packages/flow/tests/`, docs in
`packages/flow/docs/`, and the schema travels as package data under `sequence_extensions.schemas`.
