---
id: CP-030
type: capability
title: Reuse a sub-workflow as one step
summary: A reusable sub-workflow runs as one step in a larger campaign, stays runnable on its own, and yields one complete record when nested
date: 2026-10-21
status: current
---

# Reuse a sub-workflow as one step

## Purpose

The team reusing a sub-workflow uses this capability to run it as one step in a larger campaign;
without it, the sub-workflow cannot stay runnable on its own or keep one complete record when nested.

---

A reusable sub-workflow — a calibration campaign, a report phase, a model build — can be run as one step inside a larger campaign, stay runnable on its own, and keep one complete record when nested. It may itself contain further nested steps, and several levels may run concurrently.

**The request** is "run this reusable sub-workflow as one step in a larger campaign."

**The goal** is a sub-workflow that stays runnable on its own and folds into one run with one complete record when nested.

**The observable outcome** is that the whole tree is one run with one complete record, nested steps appear under their parents, and the sub-workflow still runs on its own at top level. A step may start other steps and hand back their unfinished results; the run waits for them while unrelated work continues, and the returned work belongs to the same run rather than starting another. Nesting may itself contain further nesting, a nested failure is recorded for the sub-workflow and for the failing child, and fan-out inside a reused sub-workflow works at a concurrency limit of one. Starting a second run inside an active run is refused.

1. The whole tree is one run with one complete record, and nested steps appear under their parents.
2. The reused sub-workflow still runs on its own at top level.
3. A step may start other steps and return their unfinished results; the run waits for them while unrelated work continues and records them inside the same run's record.
4. Nesting may go several levels deep and several nested levels may run concurrently; fan-out inside a reused sub-workflow works at a concurrency limit of one.
5. Starting a second run inside an active run is refused; a nested failure is recorded for the sub-workflow and for the failing child; under the reference-log promise in (Keep a run log byte-stable for reference storage) `CP-029`, identical nested fan-out produces the same log bytes.

**Where it fits.** Composing and resolving a step's dependency graph, including returned work, is the futures package's (Compose and evaluate a dependency graph) capability; concurrent runs at top level are (Run flows concurrently in one process) `CP-023`; retry and time-limit policy on a nested sub-workflow is (Retry, back off, and bound a task) `CP-019`; the run record is (Audit a run) `CP-020`; fingerprinting determinism is (Verify two runs executed identically) `CP-025`. Composition and one-node run-boundary decisions are recorded in the product-wide decision archive.

**Where it strains.** A time limit on a nested sub-workflow bounds only that node's own attempt, not its inner steps or returned work, and a timed-out attempt is abandoned so its late result never enters the record.
