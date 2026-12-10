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

The engineer running compute-heavy Python uses this capability to spread the
work across several cores of one machine; without it, the compute stays on one
core and the campaign sees no speedup.

---

Compute-heavy tasks run on several cores of one machine at the same time, with
the same campaign and the same complete record.

**The request** is "use several cores for pure-Python compute."

**The goal** is to keep the campaign and its complete record unchanged while the
work moves to several cores of one machine.

**The observable outcome** is that two compute-heavy tasks on two cores beat the
one-core wall time; the record is complete the moment the campaign returns,
including attempts that ran on another core.

1. Two compute-heavy tasks on two cores beat the one-core wall time by a wide
   margin.
2. The record is complete the moment the campaign returns, including attempts
   that ran on another core.
3. A step whose dependency failed never starts and gets one record marking it
   skipped.
4. A budget failure from another core still names its step and its attempt.
5. Work that cannot be moved to another core is recorded skipped at once.

**The evidence** is `packages/flow/tests/test_process_pool.py` — results, retries and
error records, dependency skips, a budget failure carried back from another
core, and wall-time gain.

**Where it fits.** Thread-mode concurrency and limits are
(Run independent tasks concurrently) `CP-017` and
(Bound the concurrency) `CP-021`.

**Where it strains.** Only work that can move to another core benefits; work
that cannot is skipped at once, and running beyond one machine is out of scope.
