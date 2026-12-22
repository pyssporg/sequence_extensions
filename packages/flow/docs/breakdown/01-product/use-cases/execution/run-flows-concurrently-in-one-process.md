---
id: CP-023
type: capability
title: Run flows concurrently in one process
summary: Separate graphs run concurrently while each graph excludes overlapping runs through finalization and abandoned work
date: 2026-12-22
status: current
---

# Run flows concurrently in one process

## Purpose

The program running several campaigns at once uses this capability to keep them side by side in one process without interference; without it, one campaign's work can stop another's and a shared context is corrupted.

---

Separate graph objects are independent campaigns that can run at the same time in one process, for example a server handling two requests. Each campaign manages its own work by default, while a caller may deliberately share one concurrency budget.

**The request** is "run two campaigns at once without one interfering."

**The goal** is to keep separate graphs concurrent while excluding overlapping runs of one graph, and to stop one campaign without stopping another.

**The observable outcome** is that separate graphs both complete with their own records. One graph admits one active `run` through finalization; an overlapping call raises a runtime error immediately instead of waiting. A sequential rerun is allowed after finalization, but after a cancelled run returns, same-graph rerun remains rejected until abandoned Python calls exit.

1. Separate graphs running at the same time in one process both complete, each leaving a complete record of its own run.
2. One graph rejects an overlapping `run` promptly with a runtime error through finalization rather than queuing or deadlocking reentrant execution.
3. A sequential same-graph rerun is allowed after finalization; after cancellation, the futures abandoned-work claims continue to reject it until those calls exit.
4. Stopping one campaign's work leaves the other campaign's remaining work to complete.
5. Each campaign manages its own work by default, while a caller may deliberately share one concurrency budget.
6. A campaign that runs process-backed work and then stops does not cancel another campaign's queued work.
7. Isolation is within one process and one machine; across hosts is out of scope.

**Where it fits.** Stopping one run is (Cancel a run) `CP-056`; concurrency limits and a shared budget are (Run a campaign in parallel within a chosen budget) `CP-017`; compute-heavy work is (Run CPU-bound tasks in parallel) `CP-022`; embedding in a host is (Embed the flow engine in a host application) `CP-027`.

**Where it strains.** Isolation is within one process and one machine; across hosts is out of scope. A deliberately shared budget means campaigns contend for it, and stopping one run does not stop another's work.
