---
id: CP-023
type: capability
title: Run flows concurrently in one process
summary: Several campaigns run at the same time in one process without interfering with each other
date: 2026-10-14
status: current
---

# Run flows concurrently in one process

## Purpose

The program running several campaigns at once uses this capability to keep them side by side in one process without interference; without it, one campaign's work can stop another's and a shared context is corrupted.

---

Several campaigns run at the same time in one process, for example a server handling two requests. Each campaign manages its own work by default, while a caller may deliberately share one concurrency budget.

**The request** is "run two campaigns at once without one interfering."

**The goal** is that each campaign manages its own work or shares a deliberately chosen budget, and stopping one does not stop the other.

**The observable outcome** is that two campaigns in one process both complete and each leaves a complete record of its own run; stopping one campaign's work leaves the other running and its remaining work completes; each manages its own work by default; a caller may deliberately share one concurrency budget; and a campaign that runs process-backed work and then stops does not cancel another campaign's queued work. Isolation is within one process and one machine.

1. Two campaigns running at the same time in one process both complete, each leaving a complete record of its own run.
2. Stopping one campaign's work leaves the other campaign's remaining work to complete.
3. Each campaign manages its own work by default, while a caller may deliberately share one concurrency budget.
4. A campaign that runs process-backed work and then stops does not cancel another campaign's queued work.
5. Isolation is within one process and one machine; across hosts is out of scope.

**Where it fits.** Stopping one run's pending evaluation work is the futures package's (Cancel an evaluation and its pending work) capability; concurrency limits and a shared budget are (Run a campaign in parallel within a chosen budget) `CP-017`; compute-heavy work is (Run CPU-bound tasks in parallel) `CP-022`; embedding in a host is (Embed the flow engine in a host application) `CP-027`.

**Where it strains.** Isolation is within one process and one machine; across hosts is out of scope. A deliberately shared budget means campaigns contend for it, and stopping one run does not stop another's work.
