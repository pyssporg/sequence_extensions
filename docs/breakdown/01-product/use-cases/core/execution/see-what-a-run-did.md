---
id: CP-024
type: capability
title: See what a run did
summary: A completed run read back at a glance — per task the attempts, the statuses, and the time spent, plus the run's verdict — without reading raw records
date: 2026-10-14
status: current
---

# See what a run did

## Purpose

The engineer asking what a finished or failed run actually did uses this
capability to read one compact account and select records; without it, the
answer is read by hand from every raw attempt.

---

A completed or failed run is read back at a glance — per task the attempts, the
statuses, and the time spent, plus the run's verdict — without reading raw
records.

**The request** is "what actually happened in this run: which nodes ran how many
times, which failed, which never started, and how the run ended?"

**The goal** is to answer that with one compact account and to select the
records of interest without reading every line.

**The observable outcome** is one compact account of a completed run — per node
path the attempts, statuses in order, and time spent, plus the run's verdict; a
node that never executed shows as skipped, not as an attempt; a run that died
before its verdict still yields the account of what did happen; the records of
interest, one node, one path, every failure, or a given attempt, can be selected
without reading every line; and the account and selection are plain data,
printable, storable, and passable to other tools.

**The evidence** is `tests/flow/test_runlog_tools.py` — selection by kind, node,
path, status, attempt; per-path account; skipped and interrupted runs;
plain-data output; the same over logs the engine wrote.

**Where it fits.** The record itself and its completeness is
(Audit a run) `CP-020`; comparing two runs is
(Verify two runs executed identically) `CP-025`.

**Where it strains.** How the need is met belongs to
(Shipped surface) `INFO-002` and (Engine design) `INFO-011`.
