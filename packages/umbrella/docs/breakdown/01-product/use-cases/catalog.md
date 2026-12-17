---
id: INFO-010
type: info
title: Use cases
summary: The use-case catalog — which package store owns each capability group and what those capabilities cover
date: 2026-10-14
status: current
---

# Use cases

## Purpose

The reader planning a campaign, shaping a result set, or checking coverage uses this catalog to find the capability leaf that owns a need; without it, the set is a flat file list.

---

Each leaf is a capability concretizing `INFO-001`, with a request, a goal, an observable outcome, and where it fits; execution leaves also cite their evidence from the test suite.

The ext helper leaves under `/packages/ext/docs/breakdown/01-product/use-cases/` cover chained sequence transformations, reshaping results between sequences and keyed records, bounded recursive walks, predicate and membership questions, set-like combination of two result lists, merging and inverting keyed maps, aggregation, and rendering or coercion for reports.

The futures leaves under `/packages/futures/docs/breakdown/01-product/use-cases/` cover dependency-ordered evaluation, chained returned work, bounded result inspection, and failure and dependent-cancellation ownership, together with static and resolved graph-shape viewing as text or plain data, step lifecycle observation, per-step attempt bounds, named input override, and selective re-evaluation of only the changed step and its dependents.

The execution leaves under `execution/` cover authoring in Python, concurrency and its bound, run cancellation, DAG ordering, retry and timeout, audit, parameters outside code, embedding, byte-stable logs, composite nodes, occurrence identity among repeats, the effective policy an attempt used, and the failure set of a run.

The inspection leaves under `inspection/` cover inspecting a flow before a run, controlling what an inspection may execute, re-inspecting with new parameters, and saving or loading the inspection plan.

The planning leaves under `planning/` cover seeing a flow before it runs, its settable inputs, a one-occurrence override, an override's effect, and a text diff of two plan exports.

The shell leaf under `shell/` is the standalone `flow-runner` application that starts flows over the core library from a shell or pipeline.

The headless leaves under `headless/` cover the minimal one-call run unit a host program calls over the core, discovering what a module can run, producing a plan without running, and reading the verdict of a finished run; the shell and the GUI are richer, separate surfaces.

The GUI leaves under the GUI `use-cases/` cover drawing the plan as a simple graph, showing attempts while a run continues, picking a flow, setting its inputs, starting a run and reading its verdict, tuning per-node policy for one run, and cancelling a running job; the folder also lists the core use cases the browser realizes.
