---
id: CP-017
type: capability
title: Run independent tasks concurrently
summary: Independent steps inside one run execute at the same time; the run returns only once every step has finished
date: 2026-10-14
status: current
---

# Run independent tasks concurrently

## Purpose

The engineer running a campaign of independent simulations uses this capability to execute them
at once; without it, the simulations run in series and the run can return while work is still
running.

---

Independent steps inside one run execute at the same time instead of in series, and the run does not return while any of its work is still running.

**The request** is "run six independent simulations at once, not in series."

**The goal** is overlapping independent work while the run returns only after all of it finishes.

**The observable outcome** is that independent steps overlap and complete together, and the run returns only after every step it launched — reachable returned work, argument dependencies, and `gather` — has finished. More ready work than can run at once waits, and the run still returns only after all of it finishes. Concurrency is bounded by the caller's chosen limit and one machine.

1. Independent steps in one run execute at the same time rather than one after another.
2. The run returns only after every step it launched — reachable returned work, argument dependencies, and `gather` — has finished; a dropped handle is an unexecuted occurrence.
3. More ready work than can run at once waits and still finishes before the run returns.
4. Concurrency is bounded by the caller's chosen limit and stays on one machine; work beyond the limit waits in the same run.
5. Work that depends on another step does not start early; ordering is (Order dependent tasks) `CP-018`.

**Where it fits.** The limit on concurrent work and a shared budget are (Bound the concurrency) `CP-021`; dependency ordering is (Order dependent tasks) `CP-018`; running several flows side by side is (Run flows concurrently in one process) `CP-023`.

**Where it strains.** Concurrency is bounded by the caller's limit and by one machine; work beyond the limit waits in the same run.
