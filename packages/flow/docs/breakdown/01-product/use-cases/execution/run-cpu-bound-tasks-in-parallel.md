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

Compute-heavy tasks run on several cores of one machine at the same time, with the same campaign
and the same complete record. The request is to use several cores for pure-Python compute; the
goal keeps the campaign and its complete record unchanged while work moves to several cores.

1. Two compute-heavy tasks on two cores beat the one-core wall time by a wide margin; the record is
   complete the moment the campaign returns, including attempts that ran on another core.
2. A step whose dependency failed never starts and gets one record marking it skipped; a budget
   failure from another core still names its step and its attempt.
3. Work that cannot be moved to another core is recorded skipped at once.

**Evidence.** `packages/flow/tests/test_process_pool.py:79` covers results, retries and error
records, dependency skips, a budget failure carried back from another core, and wall-time gain.

Thread-mode concurrency and limits are (Run independent tasks concurrently) `CP-017` and (Bound
the concurrency) `CP-021`. Only work that can move to another core benefits; work that cannot is
skipped at once, and running beyond one machine is out of scope.
