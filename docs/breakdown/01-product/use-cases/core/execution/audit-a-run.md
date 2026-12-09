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

**The observable outcome** is that the campaign's record holds 16 entries — 2
bookends, the root node, 7 simulate attempts (6 cases plus one retried), and 6
evaluations; each case's attempts are numbered in order with a failed first
attempt recorded before the successful one; a node whose dependency failed gets
exactly one record marking it skipped; the record is complete the moment the
campaign returns; and it is plain text, one entry per line, greppable and
diffable.

**The evidence** is `tests/flow/test_runlog.py` — serialization policy, writer
thread safety, schema 2; `tests/flow/test_run.py` — skipped records, bookends,
summary mode; `tests/flow/test_acceptance.py` — full log assertions.

**Where it fits.** The retry behavior that produces the attempts is
(Retry, back off, and bound a task) `CP-019`.

**Where it strains.** Replay of a run is out of scope, and how the need is
met belongs to (Shipped surface) `INFO-002` and
(Engine design) `INFO-011`.
