---
id: INFO-012
type: info
title: Running flows — local and at HPC
summary: Operational shape of running a flow — bounded local pool, HPC through the recipe pattern, subprocess timeout layering
date: 2026-10-14
status: current
---

# Running flows — local and at HPC

## Purpose

The operator planning a local or HPC run uses this leaf to see the pool defaults, recipe pattern, and timeout layering; without it, local limits and scheduler reach are guessed.

---

A flow runs on one machine: its own bounded thread pool, and its run log on that machine.

## Local and HPC

Local runs use a default pool of 16 workers, sized with `max_workers=`. Plain calls and `.submit()` both create lazy handles and do not schedule work; evaluation starts from the root's returned work, argument dependencies, and `gather` through the pool. For CPU-bound tasks, `FlowExecutor(process_workers=N)` swaps threads for processes so picklable tasks parallelize past the GIL.

The engine ships no scheduler integration; HPC is recipes, not adapters. A simulator recipe wraps `subprocess.run` with its own `timeout`, which kills a hung tool at the process level — the layer a task `timeout=` cannot reach — while a node `timeout=` bounds that node's own attempt and gives each retry a fresh limit; put it on each step that may hang (for example the simulate node), because a composite's timeout does not bound its returned children. A SLURM recipe has a submit task run `sbatch --parsable` and return the job id, and a poll task run `sacct` with `retries` large and `retry_delay_seconds` matching the poll interval. A non-zero exit maps to `RuntimeError`; the run log records it and retry policy takes over. Determinism means the same inputs, command line, and output bytes; the run log records the result path plus sha256.

This leaf owns the operational shape of running a flow: the local pool and HPC recipes. Engine semantics and limits belong to the flow engine breakdown, and install, test, and release belong to workspace operation outside this leaf. Recipe source text lives in the runner's runtime-coupled docs, `hpc-recipes.md` and `reference.md`, outside this tree.
