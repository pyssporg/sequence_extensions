---
id: INFO-055
type: info
title: Which files make up the package
summary: File map of flow core, graph/executor, configuration, planning, schema, distribution, tests, and docs; execution and recording modules are in the companion map
date: 2026-12-10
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
- `_internal/graph.py` defines `FlowGraph`, `FlowNode`, identity lookup, policy resolution, invalidation, pruning, `blocked_frontier`/`has_unresolved_nodes`/`dependents`.
- `_internal/params.py` defines `ParamSpec`, `build_param_specs`, `build_root_specs`, call layout, and `_declared_policy`.
- `_internal/executor.py` defines `FlowExecutor`, `Run`, construct/resolve/enable_auto_resolve/override/reset_overrides/export_plan/run, cancellation watcher, run-log lifecycle, and the plan load/export bridge.
- `packages/flow/src/sequence_extensions/flow/_internal/config/options.py:12` holds internal `UNSET`, defaults, validation, and signature helpers.
- `packages/flow/src/sequence_extensions/flow/_internal/config/context.py:12` holds `FlowContext`, the execution `ContextVar`, `frame_scope`, `execution_scope`, and worker/body markers.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/document.py:49` builds, validates, loads, decodes, and writes `flow-plan/3` documents.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/binding.py:53` validates a plan against the root signature and reachable node functions, binds root inputs, and stores per-identity plan entries.
- `packages/flow/src/sequence_extensions/flow/_internal/planning/schema.py:90` builds the draft 2020-12 schema from plain data.
- `packages/flow/src/sequence_extensions/schemas/flow-plan-3.schema.json:1` is the checked-in normative schema, shipped as package data.

Execution helpers and recording modules are (Execution and recording modules) `INFO-063`.

The distribution is `sequence-extensions-engine`, declared in
`packages/flow/pyproject.toml:6`; tests live in `packages/flow/tests/`, docs in
`packages/flow/docs/`, and the schema travels as package data under `sequence_extensions.schemas`.
