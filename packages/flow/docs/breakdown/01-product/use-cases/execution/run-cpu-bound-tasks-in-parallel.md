---
id: CP-022
type: capability
title: Run CPU-bound tasks in parallel
summary: Compute-heavy tasks run on several cores of one machine at the same time, without rewriting the campaign or losing its record
date: 2026-10-14
status: current
---

# Run CPU-bound tasks in parallel

## Purpose

The engineer running compute-heavy Python uses this capability to spread the work across several
cores of one machine; without it, the compute stays on one core and the campaign sees no speedup.

---

Compute-heavy tasks run on several cores of one machine at the same time, with the same campaign and the same complete record. The engineer wants pure-Python compute spread across cores without rewriting the campaign.

**The request** is "spread this compute-heavy Python work across several cores of one machine."

**The goal** is multi-core execution with the campaign, its result, and its complete record unchanged.

**The observable outcome** is that compute-heavy steps overlap across cores of one machine while the campaign returns the same result and one complete record as before, including attempts that ran on another core. A step whose dependency failed never starts and gets one record marking it skipped. A task that fails, times out, or crashes off the main core still names its step and attempt in the record, and the run ends with the failure rather than hanging.

1. Compute-heavy steps run at the same time on several cores of one machine, while the campaign keeps its result and one complete record.
2. The record is complete when the campaign returns, including attempts that ran on another core.
3. A step whose dependency failed never starts and is recorded as skipped once.
4. A failure, timeout, or crash in a task running off the main core is recorded against its step and attempt, and the run returns instead of hanging.
5. Starting nested work inside a task that runs off the main core is refused with a clear error, and running beyond one machine is out of scope.

**Where it fits.** Running independent steps concurrently in one process is (Run independent tasks concurrently) `CP-017`; the chosen limit and a shared budget are (Bound the concurrency) `CP-021`.

**Where it strains.** Only work that can leave the main core gets the speedup; work that cannot is refused or stays on one core, and running beyond one machine is out of scope.
