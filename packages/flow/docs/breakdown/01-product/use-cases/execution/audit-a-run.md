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

The engineer defending a run's verdict uses this capability to keep one complete
ordered record of every attempt and skip; without it, the verdict cannot name
which case ran, which failed, or what value each produced.

---

A verdict becomes defensible because the run leaves one complete, ordered record
of which case ran, which failed on which attempt, what value each produced, and
when.

**The request** is "prove what happened in this run."

**The goal** is to make the record outlive the run, readable later with
standard tools as one entry per line.

**The observable outcome** is that the campaign's record holds 16 entries — an
opening and a closing record, one for the campaign itself, 7 simulate attempts
(6 cases plus one retried), and 6 evaluations — and it is complete the moment
the campaign returns, plain text, one entry per line, greppable and diffable.

1. The record holds 16 entries: an opening and a closing record, one for the
   campaign itself, 7 simulate attempts (6 cases plus one retried), and 6
   evaluations.
2. Each case's attempts are numbered in order, and a failed first attempt is
   recorded before the successful one.
3. A step whose dependency failed gets exactly one record marking it skipped.
4. The record is complete the moment the campaign returns, one plain-text entry
   per line, greppable and diffable.
5. A failed run still leaves the records it produced; the record explains the
   failure but does not re-run it.

**The evidence** is `packages/flow/tests/test_runlog.py` — serialization policy and
concurrent writes; `packages/flow/tests/test_run.py` — skipped records, bookends,
summary mode; `packages/flow/tests/test_acceptance.py` — full record assertions.

**Where it fits.** The retry behavior that produces the attempts is
(Retry, back off, and bound a task) `CP-019`.

**Where it strains.** Replay by re-execution is out of scope: the record proves
what ran, and a re-run is a fresh run.
