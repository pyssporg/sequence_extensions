---
id: CP-083
type: capability
title: Decide what to re-run from a failure set
summary: An engineer decides what to re-run from the failure list, which holds settled failures and dependency skips, never retried successes or cancelled work, and an empty list proves only no settled failure
date: 2026-12-15
status: current
---

# Decide what to re-run from a failure set

## Purpose

The engineer deciding what to re-run uses this capability to read the failure list instead of
trusting the run verdict alone; without it, retried successes, dependency skips, and cancelled work
are misread.

---

After a run that did not deliver everything the caller wanted, the engineer reads the failure list to decide what to re-run rather than trusting the run's overall verdict alone. The list holds settled failures and steps blocked by a failed dependency; a step that failed once and succeeded within its retry budget is absent, and cancelled or unfinished work is neither a success nor a listed failure.

**The request** is "what should I re-run after this run?"

**The goal** is a re-run decision from the failure list rather than the root verdict alone.

**The observable outcome** is that the failure list names the work to re-run, including dependency-blocked steps, while retried successes stay out. Repeated occurrences of the same step collapse to one entry; the separate occurrence record tells which repeated submission failed. Cancelled or unfinished work is not listed. An empty list proves only that no settled step failed, not that every value was what the caller wanted, and a run can finish successfully while the failure list is non-empty.

1. A step that failed once and succeeded within its retry budget is absent from the failure list.
2. Settled failures and dependency-blocked skips appear in the list, so the decision does not rest on the run's overall verdict alone.
3. Cancelled or unfinished work is neither a success nor a listed failure.
4. The list names work to re-run at step level; repeated occurrences collapse to one entry, while the occurrence record identifies which one failed.
5. An empty list proves only that no settled step failed; a run can finish successfully and still have a non-empty failure list.

**Where it fits.** The failure list itself is (Read the failure set of a run) `CP-079`; the occurrence a failing step belongs to is (Identify one occurrence among repeats) `CP-077`; the complete record is (Audit a run) `CP-020`.

**Where it strains.** The list holds settled failures and dependency-blocked skips; cancelled or unfinished work is neither. Reading only the run's overall verdict misses failures, and an empty list does not prove every step produced the value the caller wanted.
