---
id: INFO-055
type: info
title: Which files make up the package
summary: File map of flow core, graph/executor, configuration, planning, schema, distribution, tests, and docs; execution and recording modules are in the companion map
date: 2026-12-21
status: current
---

# Which files make up the package

## Purpose

The engineer locating a flow behaviour uses this node to find the module that owns it; without
it, changes land in the wrong private package or duplicate a role across modules.

---

The flow distribution owns one import package at `packages/flow/src/sequence_extensions/flow/`,
the schemas beside it, and the tests and docs beside the package.

- `__init__.py` is the public surface: exactly `node`, `gather`, `FlowGraph`, `FlowNode`, `FlowExecutor`, `Run`, `RunLog`.
- `packages/flow/src/sequence_extensions/flow/_internal/graph.py:83` defines `FlowGraph`, `FlowNode` (including completion-aware `result` and the persistent `_future`/`_future_config` with initial construction, active-pass hooks, and future-state clearing on invalidation), `GraphNodes` (`flatten_nodes`, `unique_node_list`, `substitute_refs`), identity lookup, `argument_deps`, policy resolution, invalidation, pruning, `blocked_frontier`/`has_unresolved_nodes`/`dependents`.
- `packages/flow/src/sequence_extensions/flow/_internal/params.py:12` defines `ParamSpec` and `Params` (`parent_param_value_ids`, `build_param_specs`, `build_root_specs`, `_declared_policy`, `build_execution_call` including gather template/dependency arguments), call layout.
- `packages/flow/src/sequence_extensions/flow/_internal/executor.py:26` defines `FlowExecutor` (`_validated_policy_mapping` and the graph operations), `Run`, construct/resolve/enable_auto_resolve/override/reset_overrides/export_plan/run, declared-graph validation through the public `validate` helper at the end of `construct` and on entry to `resolve`/`run` (`CycleError`), and the plan load/export bridge; `construct` accepts a lazy `FlowNode` root (root-only when `auto_resolve=False`, body expanded when `auto_resolve=True`) or the legacy bare `@node` function path, resolve and run dispatch through sessions, which own lazy-child expansion, the run log lifecycle, cancellation watcher, completion-condition run loop, and finalization.
- `packages/flow/src/sequence_extensions/flow/_internal/config/options.py:12` holds internal `Unset` (`get_unset` alias), defaults, and `OptionChecks` validation/signature helpers.
- `packages/flow/src/sequence_extensions/flow/_internal/config/context.py:12` holds `FlowContext`, the execution `ContextVar`, and `Context` (`frame_scope`, `execution_scope`, accessors, worker/body markers).
- `packages/flow/src/sequence_extensions/flow/_internal/planning/document.py:30` defines `PlanDocument`, which builds, validates, loads, decodes, and writes `flow-plan/3` documents.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/binding.py:11` defines `PlanBinding`, which validates a plan against the root signature and reachable node functions, binds root inputs, and stores per-identity plan entries.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/schema.py:26` defines `PlanSchema` (`plan_schema` alias), which builds the draft 2020-12 schema from plain data.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/resolution.py:29` defines `NodeResolver`, which applies plan entries, builds detached root handles and registers or resubmits occurrence nodes, creates gather-kind nodes with template/dependency metadata, and handles overrides/reset.
- `packages/flow/src/sequence_extensions/schemas/flow-plan-3.schema.json:1` is the checked-in normative schema, shipped as package data.

Execution helpers and recording modules are (Execution and recording modules) `INFO-063`.

The distribution is `sequence-extensions-engine`, declared in
`packages/flow/pyproject.toml:6`; tests live in `packages/flow/tests/`, docs in
`packages/flow/docs/`, and the schema travels as package data under `sequence_extensions.schemas`.
