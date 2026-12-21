---
id: CP-017
type: capability
title: Run a campaign in parallel within a chosen budget
summary: Independent steps in one run overlap within a caller-chosen concurrency limit, a shared budget stays usable across runs, and the run returns only after all launched work finishes
date: 2026-10-14
status: current
---

# Run a campaign in parallel within a chosen budget

## Purpose

The engineer running independent simulations uses this capability to overlap them within a chosen concurrency limit and share one budget across runs; without it, work runs in series, exceeds the licence, or leaves a shared budget unusable.

---

Independent steps inside one run overlap instead of running in series. The caller chooses how many run at once and may share one budget across several runs, and the run returns only after every step it launched has finished.

**The request** is "run six independent simulations at once, never more than my licence allows, and share one budget across runs when I choose."

**The goal** is overlapping independent work within a caller-chosen limit, with the run returning only after all launched work finishes and a shared budget remaining usable across runs.

**The observable outcome** is that independent steps overlap and complete together; a step with a dependency waits for it; the run returns only after all launched work finishes; more ready work than the limit waits; a shared budget serves several runs and remains usable after each run and after a failure; an unusable limit is rejected before any step starts; and concurrency stays within one machine.

1. Independent steps in one run overlap rather than run one after another; work that depends on another step waits for it (Order dependent tasks) `CP-018`.
2. The run returns only after all launched work finishes; work beyond the limit waits and still finishes before the run returns.
3. Concurrency never exceeds the caller's chosen limit; a limit of one runs ready work one at a time.
4. A shared budget serves several runs that contend for the same limit, and it remains usable after each run and after a failure.
5. An unusable limit is rejected before any step starts; concurrency stays within one machine.

**Where it fits.** Dependency ordering is (Order dependent tasks) `CP-018`; running several flows side by side is (Run flows concurrently in one process) `CP-023`; compute-heavy work in separate processes is (Run CPU-bound tasks in parallel) `CP-022`.

**Where it strains.** Concurrency is bounded by the caller's chosen limit and one machine; a limit chosen too low serializes work, and runs sharing one budget compete for it.
