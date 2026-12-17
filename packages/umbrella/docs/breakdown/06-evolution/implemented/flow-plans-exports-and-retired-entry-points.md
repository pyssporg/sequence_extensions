---
id: IMP-044
type: imp
title: Flow plans, exports, and retired entry points
summary: The flow-plan/3 document shape, exports, executor precedence, external comparison, and retired entry points
date: 2026-12-15
status: implemented
---

# Flow plans, exports, and retired entry points

## Purpose

The flow maintainer deciding how a plan is exported, compared, or replaced uses this item to see the plan document shape and the retired entry points; without it, callers keep old entry points or lose the export contract.

---

Both exports carry `flow-plan/3`, a graph document: schema marker, root input values, per-node entries (id, name, kind `node`/`gather`, path, instance, `auto_resolve`, policy, parameters), and edges; no executor setting. A parameter entry carries `name`, `type`, `required`, `default`, and optional `value`, `read_only`, and `reason`; a dependency-supplied parameter is read-only (`supplied by another step`). The inspection export omits per-node parameter `value` fields; `values=True` keeps them. Root input values remain in both exports so an inspection plan can be loaded and run later.

Executor keywords carry the execution settings — `pool`, `max_workers`, `process_workers`, `log`, `summary`, `fixed_clock`, `name`. Precedence is an explicit value in code, then plan policy, then an `@node` keyword, then the built-in default.

Plan and run comparison are external: plans and run logs are plain JSON, and `RunLog` ships no comparison member. `find(...)` selects a node by identity; `blocked_frontier` pairs stopped nodes with unresolved dependencies; `has_unresolved_nodes` is true while any node lacks a value; `dependents` returns a node's direct dependents by identity — the nodes whose arguments hold its value, the forward complement to `blocked_frontier`.

The old entry points leave the public surface:

| Leaves | Replacement |
|---|---|
| `execute_flow` | `construct` plus `run` |
| `plan_document` | `construct` plus `resolve` |
| `execute_plan` | `construct(..., plan=...)` plus `run` |
| `apply_override` | `override` |
| `diff_plans` | none; exported plans are compared with external tools |
| `plan_manifest` | none; the inspection `export_plan` is the plan |
| `RunOptions`, `NodePolicy` | `FlowExecutor` keywords, `@node` keywords, plan fields |
| `NodeIdentity` | `FlowNode` |
