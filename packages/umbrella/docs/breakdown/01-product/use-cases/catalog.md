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

The futures leaves under `/packages/futures/docs/breakdown/01-product/use-cases/` are split into three topic folders: `future/` covers running and inspecting one step on its own, retry and time limits, and observing a step's lifecycle; `graph/` covers inspecting and validating a graph and finding the origin of a failure; `pool/` covers composing and evaluating a dependency graph, controlling re-evaluation of a graph, and cancelling an evaluation's active and pending work.

The execution leaves under `execution/` cover authoring in Python, parallel execution within a chosen budget, CPU-bound execution, side-by-side flows, run cancellation, dependency ordering, retry and timeout, auditing a run, setting parameters and policy outside code, embedding, reference logs, reusable sub-workflows, reading the failure set, and verifying two runs executed identically.

The inspection leaf under `inspection/` covers inspecting a flow before a run, including cheap nested work, the opened safe or chosen scope, re-inspection with new parameters, and saving or loading the inspection plan.

The planning leaves under `planning/` cover seeing and exporting a flow plan before it runs, its settable inputs, and overriding one occurrence with a preview of the effect.

The shell leaves under `shell/` cover the standalone `flow-runner` application that starts local runs over the core library from a shell or pipeline and the recipe path for running a flow at HPC.

The headless leaves under `headless/` cover the minimal one-call run unit a host program calls over the core and discovering what a module can run; the shell and the GUI are richer, separate surfaces.

The GUI leaves under the GUI `use-cases/` cover preparing a run in the browser, starting a run and reading its verdict, watching a run while it runs, and cancelling a running job; the folder also lists the core use cases the browser realizes.
