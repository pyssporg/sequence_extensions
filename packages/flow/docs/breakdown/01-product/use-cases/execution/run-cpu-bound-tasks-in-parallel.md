---
id: CP-022
type: capability
title: Run CPU-bound tasks in parallel
summary: Compute-heavy tasks run in separate processes on several cores of one machine at the same time, without rewriting the campaign or losing its record
date: 2026-10-14
status: current
---

# Run CPU-bound tasks in parallel

## Purpose

The engineer running compute-heavy Python uses this capability to spread process-backed work across several cores of one machine; without it, the compute stays in one process and the campaign sees no speedup.

---

Compute-heavy tasks run as process-backed work in separate processes on several cores of one machine at the same time, with the same campaign and the same complete record. The engineer wants pure-Python compute spread across cores without rewriting the campaign.

**The request** is "spread this compute-heavy Python work across several cores of one machine."

**The goal** is process-backed multi-core execution with the campaign, its result, and its complete record unchanged.

**The observable outcome** is that compute-heavy steps overlap across separate processes on one machine while the campaign returns the same result and one complete record as before, including attempts that ran in a separate process. A step whose dependency failed never starts and gets one record marking it skipped. A task that fails, times out, or crashes in a separate process still names its step and attempt in the record, and the run ends with the failure rather than hanging.

1. Compute-heavy steps run as separate processes at the same time on several cores of one machine, while the campaign keeps its result and one complete record.
2. The record is complete when the campaign returns, including attempts that ran in a separate process.
3. A step whose dependency failed never starts and is recorded as skipped once.
4. A failure, timeout, or crash in separate-process work is recorded against its step and attempt, and the run returns instead of hanging.
5. Running beyond one machine is out of scope.

**Where it fits.** Per-attempt time limits and retries are the futures package's (Set retry and time limits on a step) capability; running one step directly is its (Run and inspect one step on its own) capability; parallel work within one process, including the chosen limit and a shared budget, is (Run a campaign in parallel within a chosen budget) `CP-017`; dependency ordering is (Order dependent tasks) `CP-018`; concurrent flows are (Run flows concurrently in one process) `CP-023`.

**Where it strains.** Only work placed in a separate process gets multi-core speedup; work that stays in one process gains none. Work in a separate process cannot start nested work, so that fan-out must be built in the parent, and running beyond one machine is out of scope.
