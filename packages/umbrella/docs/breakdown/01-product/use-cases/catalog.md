---
id: INFO-010
type: info
title: Use cases
summary: The use-case catalog — graph substrate CP-066..CP-069 under graph core/, execution CP-016..CP-027, CP-029, CP-030, CP-056 under core/execution/, inspection CP-045, CP-049, CP-051, CP-055 under core/inspection/, planning CP-031..CP-035 under core/planning/, shell CP-028 under shell/, headless CP-057 under headless/, GUI CP-038 and CP-062 under gui/
date: 2026-10-14
status: current
---

# Use cases

## Purpose

The reader planning a campaign, shaping a result set, or checking coverage uses this catalog to find the capability leaf that owns a need; without it, the set is a flat file list.

---

Each leaf is a capability concretizing `INFO-001`, with a request, a goal, an observable outcome, and where it fits; execution leaves also cite their evidence from the test suite.

The ext helper leaves under `/packages/ext/docs/breakdown/01-product/use-cases/core/` are `CP-063`..`CP-065`; together they cover chained sequence transformations, reshaping results between sequences and keyed records, and bounded recursive walks.

The graph substrate leaves under `/packages/graph/docs/breakdown/01-product/use-cases/core/` are `CP-066`..`CP-069`; together they cover dependency-ordered evaluation, chained returned work, bounded inspection, and isolated acyclic evaluations.

The execution leaves under `core/execution/` are `CP-016`..`CP-027`, `CP-029`, `CP-030`, and `CP-056`; together they cover authoring in Python, concurrency and its bound, run cancellation, DAG ordering, retry and timeout, audit, parameters outside code, embedding, byte-stable logs, and composite nodes.

The inspection leaves under `core/inspection/` are `CP-045`, `CP-049`, `CP-051`, and `CP-055`; together they cover inspecting a flow before a run, controlling what an inspection may execute, re-inspecting with new parameters, and saving or loading the inspection plan.

The planning leaves under `core/planning/` are `CP-031`..`CP-035`, which cover seeing a flow before it runs, its settable inputs, a one-occurrence override, an override's effect, and a text diff of two plan exports.

The shell leaf under `shell/` is `CP-028`, the standalone `flow-runner` application that starts flows over the core library from a shell or pipeline.

The headless leaf under `headless/` is `CP-057`, the minimal one-call run unit a host program calls over the core; the shell and the GUI are richer, separate surfaces.

The GUI leaves under `gui/` are `CP-038`, which draws the plan as a simple graph, and `CP-062`, which shows attempts while a run continues; the folder also lists the core use cases the browser realizes.
