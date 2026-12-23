---
id: IMP-058
type: imp
title: Portable override and exploration plans
summary: Only current flow-plan/4 override-and-exploration documents are supported; code synchronization recomposes before Resolve or fresh Execute
date: 2026-12-22
status: selected
---

# Portable override and exploration plans

## Purpose

The maintainer implementing portable plan restoration uses this item to separate saved overrides and exploration from executable authority and old-version acceptance; without it, cached composition, metadata, or an old version path could silently override current code.

---

Can a saved plan preserve caller intent and exploration without becoming executable runtime state or accepting old plan versions? Cached composition and metadata cannot prove that current code would produce the same graph or editability. Resolve returns provisional snapshots without a run log (`packages/flow/docs/breakdown/02-architecture/flow-public-members-and-executor-operations.md:24`).

The original structural-snapshot contract, `DR-025`, and the override-and-exploration contract, `DR-026`, remain archived history. The user-approved current decision is (Only current override and exploration plans are supported) `DR-027`, which supersedes `DR-026` while carrying its operative contract forward.

Only current `flow-plan/4` override-and-exploration documents are supported. Authoritative content is the selected root and root inputs, explicit parameter, policy, and `auto_resolve` overrides, and which composite occurrences were expanded with their known relationships. Cached nodes, edges, and effective metadata are view data only. No outcomes or provisional values are stored. Strict restore reproduces unvalidated exploration for display with zero body calls and confers no executable authority.

Before Resolve, Execute, or permitted automatic expansion, code synchronization recomposes necessary composition and applies explicit overrides with code-wins. Root false gives root-only fresh planning. Manual Resolve may recompose prerequisite composites, executes only required tasks, and writes no log. Execute recomposes everything fresh with complete logs.

Cached `read_only`, `reason`, and effective values are never trusted. Supplied/propagated provenance and value-equality heuristics are removed, and changed code produces stale-identity diagnostics. Only current v4 readers, one current export, schema, fixtures, examples, and CLI/API behavior remain. Every non-v4 marker receives a clear unsupported-version error before any node body.

One node primitive, six public flow names, zero dependencies, occurrence identity, the real always-active GUI root and plan, run-log schema and goldens, and current v4 lossless values remain unchanged. `IMP-028` retains its independent rule. Historical archive entries remain history.

Acceptance now requires deletion and simplification evidence, explicit unsupported-version tests, override/exploration round-trips, code-synchronized operations, stale-identity diagnostics, prerequisite-limited Resolve, fresh Execute, runner and GUI integration, and full verification. Earlier results are historical progress only. Work stops if cached structure or metadata becomes execution authority or any non-current path remains.
