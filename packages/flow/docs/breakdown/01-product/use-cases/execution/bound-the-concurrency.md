---
id: CP-021
type: capability
title: Bound the concurrency
summary: Concurrent work never exceeds a limit the caller chooses; a caller may instead share one budget across several runs, and the budget remains usable after each run
date: 2026-10-14
status: current
---

# Bound the concurrency

## Purpose

The engineer whose licence allows only eight simulators uses this capability to cap concurrent
work and to share one budget across runs; without it, the run exceeds the licence and a
caller-owned budget is left unusable.

---

Concurrent steps never exceed a limit the caller chooses. A caller may instead bring one shared budget that serves several runs and remains usable after each run, including after a failure.

**The request** is "never run more than the eight simulators my licence allows, and share one budget across runs when I choose."

**The goal** is to cap concurrent steps at a caller-chosen limit and keep a caller-supplied shared budget usable across runs.

**The observable outcome** is that no more than the chosen limit of ready steps run at once, and a higher limit lets that many run together. Two runs sharing one budget contend for the same limit, and a run leaves the shared budget usable for later runs; a failed run also leaves it usable. A limit the run cannot use is rejected before any step runs.

1. A limit of one runs ready steps one at a time; a higher limit lets that many ready steps run at once and never more.
2. With a shared budget, runs contend for the same limit, and a run leaves the shared budget usable for later runs.
3. A failed run leaves a caller-supplied shared budget usable for a later run.
4. A limit the run cannot use is rejected before any step starts.
5. Concurrency is bounded within one machine; a limit chosen too low serializes work, and runs sharing one budget compete for it.

**Where it fits.** Independent tasks running at the same time is (Run independent tasks concurrently) `CP-017`; sharing a budget across concurrent runs is (Run flows concurrently in one process) `CP-023`.

**Where it strains.** A hard limit chosen too low serializes work, runs sharing one budget compete for it, and a limit stays within one machine.
