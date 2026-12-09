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
work across several cores of one machine; without it, many threads serialize the
compute and the campaign sees no speedup.

---

Compute-heavy tasks run on several cores of one machine at the same time, with
the same campaign and the same complete record.

**The request** is "use several cores for pure-Python compute."

**The goal** is to keep the campaign and its complete record unchanged while the
work moves to several cores of one machine.

**The observable outcome** is that two compute-heavy tasks on two cores beat the
one-core wall time by a wide margin; the record is complete the moment the
campaign returns, including attempts that ran in other processes; a task whose
dependency failed never starts and gets one record marking it skipped; a budget
failure from another process still names its task and its attempt; and work that
cannot be moved to another process is recorded skipped at once.

**The evidence** is `tests/flow/test_process_pool.py` — results, retry and error
record replay, dependency skip, dispatch failure, timeout transport, exit
cancellation, wall-time gain.

**Where it fits.** Thread-mode concurrency and limits are
(Run independent tasks concurrently) `CP-017` and
(Bound the concurrency) `CP-021`.

**Where it strains.** Running beyond one machine is
(Running flows local and at HPC) `INFO-012`, and how the need is met
belongs to (Shipped surface) `INFO-002` and
(Engine design) `INFO-011`.
