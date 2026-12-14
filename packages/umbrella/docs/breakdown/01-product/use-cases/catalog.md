---
id: INFO-010
type: info
title: Use cases
summary: The use-case catalog — ext CP-063..CP-074 under ext use-cases/, graph substrate CP-066..CP-069, CP-075, CP-076 under graph use-cases/, execution CP-016..CP-027, CP-029, CP-030, CP-056, CP-077..CP-079 under execution/, inspection CP-045, CP-049, CP-051, CP-055 under inspection/, planning CP-031..CP-035 under planning/, shell CP-028 under shell/, headless CP-057, CP-080..CP-082 under headless/, GUI CP-038, CP-062, CP-083..CP-087 under the GUI use-cases
date: 2026-10-14
status: current
---

# Use cases

## Purpose

The reader planning a campaign, shaping a result set, or checking coverage uses this catalog to find the capability leaf that owns a need; without it, the set is a flat file list.

---

Each leaf is a capability concretizing `INFO-001`, with a request, a goal, an observable outcome, and where it fits; execution leaves also cite their evidence from the test suite.

The ext helper leaves under `/packages/ext/docs/breakdown/01-product/use-cases/` are `CP-063`..`CP-074`; together they cover chained sequence transformations, reshaping results between sequences and keyed records, bounded recursive walks, predicate and membership questions, set-like combination of two result lists, merging and inverting keyed maps, aggregation, and rendering or coercion for reports.

The graph substrate leaves under `/packages/graph/docs/breakdown/01-product/use-cases/` are `CP-066`..`CP-069`, `CP-075`, and `CP-076`; together they cover dependency-ordered evaluation, chained returned work, bounded inspection, isolated acyclic evaluations, a shared dependency that is evaluated once, and failure ownership.

The execution leaves under `execution/` are `CP-016`..`CP-027`, `CP-029`, `CP-030`, `CP-056`, and `CP-077`..`CP-079`; together they cover authoring in Python, concurrency and its bound, run cancellation, DAG ordering, retry and timeout, audit, parameters outside code, embedding, byte-stable logs, composite nodes, occurrence identity among repeats, the effective policy an attempt used, and the failure set of a run.

The inspection leaves under `inspection/` are `CP-045`, `CP-049`, `CP-051`, and `CP-055`; together they cover inspecting a flow before a run, controlling what an inspection may execute, re-inspecting with new parameters, and saving or loading the inspection plan.

The planning leaves under `planning/` are `CP-031`..`CP-035`, which cover seeing a flow before it runs, its settable inputs, a one-occurrence override, an override's effect, and a text diff of two plan exports.

The shell leaf under `shell/` is `CP-028`, the standalone `flow-runner` application that starts flows over the core library from a shell or pipeline.

The headless leaves under `headless/` are `CP-057` and `CP-080`..`CP-082`: the minimal one-call run unit a host program calls over the core, plus discovering what a module can run, producing a plan without running, and reading the verdict of a finished run; the shell and the GUI are richer, separate surfaces.

The GUI leaves under the GUI `use-cases/` are `CP-038`, which draws the plan as a simple graph, `CP-062`, which shows attempts while a run continues, and `CP-083`..`CP-087`, which pick a flow, set its inputs, start a run and read its verdict, tune per-node policy for one run, and cancel a running job; the folder also lists the core use cases the browser realizes.
