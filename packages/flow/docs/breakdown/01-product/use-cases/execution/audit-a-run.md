---
id: CP-020
type: capability
title: Audit a run
summary: Every run leaves one complete, ordered record — each attempt, each skip, and the run's verdict, readable with plain tools
date: 2026-10-14
status: current
---

# Audit a run

## Purpose

The engineer defending a run's verdict uses this capability to keep one complete ordered record
of every attempt and skip; without it, the verdict cannot name what failed or produced what.

---

One complete ordered record makes a verdict defensible: it names which case ran, which failed on
which attempt, what value each produced, and when. The request is "prove what happened in this
run"; the record outlives the run, readable later with standard tools as one entry per line, and
is complete the moment the campaign returns.

1. The record holds 16 entries: an opening and closing record, one for the campaign itself, 7
   simulate attempts (6 cases plus one retried), and 6 evaluations.
2. Each case's attempts are numbered in order; a failed first attempt is recorded before the
   successful one.
3. A step whose dependency failed gets exactly one record marking it skipped.
4. The record is plain text, one entry per line, greppable and diffable; a failed run still
   leaves the records it produced and explains the failure without re-running it.

**Evidence.** `packages/flow/tests/test_runlog.py:25` covers serialization policy and `:301`
concurrent writes; `packages/flow/tests/test_run.py:23` covers skipped records, bookends, and
summary mode; `packages/flow/tests/test_acceptance.py:107` covers full record assertions.

The retry behavior that produces the attempts is (Retry, back off, and bound a task) `CP-019`.
Replay by re-execution is out of scope: the record proves what ran, and a re-run is a fresh run.
