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

Each active leaf is a capability concretizing `INFO-001`, with a request, a goal, an observable outcome, acceptance points, and where it fits and strains; proofs live in the verification layer, not in the leaf.

The ext helper leaves under `/packages/ext/docs/breakdown/01-product/use-cases/` cover chained sequence transformations, reshaping results between sequences and keyed records, bounded recursive walks, predicate and membership questions, set-like combination of two result lists, merging and inverting keyed maps, aggregation, and rendering or coercion for reports.

The futures leaves under `/packages/futures/docs/breakdown/01-product/use-cases/` are split into three topic folders: `future/` covers running one step on its own and returning its exact result, waiting for and inspecting its result, observing its lifecycle, retry and time limits, passing another step's future as an input, overwriting one input of a built step, and clearing a step's stored run state; `graph/` covers iterating over a graph's nodes, retrieving the graph from a node, inspecting a graph's shape and connections, validating a graph and rejecting cycles, and finding the origin of a failure behind a node that did not run; `pool/` covers dependency-ordered evaluation including returned-work resolution, failure and dependent-cancellation ownership, selective re-evaluation of only the changed step and its dependents, forcing a full chain re-run, and cancelling an evaluation and its pending work.

The execution leaves under `execution/` cover authoring in Python, concurrency, parallel tasks and concurrent flows, its bound, run cancellation, DAG ordering, retry and timeout, auditing and reading what a run did, exporting a run's arguments and outputs for documentation and debugging, parameters outside code, embedding, byte-stable reference logs and reproducible log content, composite nodes and reusable sub-workflows, occurrence identity and matching a result or failure to its occurrence, seeing the effective policy and knowing which policy setting wins, reading the failure set of a run and deciding what to re-run, and verifying two runs executed identically and comparing two run logs externally.

The inspection leaves under `inspection/` cover inspecting a flow before a run, controlling what an inspection may execute, re-inspecting with new parameters, and saving or loading the inspection plan.

The planning leaves under `planning/` cover seeing a flow before it runs, its settable inputs, a one-occurrence override, an override's effect, and a text diff of two plan exports.

The shell leaf under `shell/` is the standalone `flow-runner` application that starts flows over the core library from a shell or pipeline.

The headless leaves under `headless/` cover the minimal one-call run unit a host program calls over the core, discovering what a module can run, producing a plan without running, and reading the verdict of a finished run; the shell and the GUI are richer, separate surfaces.

The GUI leaves under the GUI `use-cases/` cover seeing the plan as a graph, showing attempts while a run continues, picking a flow, setting its inputs, starting a run and reading its verdict, tuning per-node policy for one plan occurrence, and cancelling a running job; the folder also lists the core use cases the browser realizes.
