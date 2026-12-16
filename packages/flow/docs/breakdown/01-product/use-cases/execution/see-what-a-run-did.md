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

The engineer asking what a finished or failed run actually did uses this capability to read one
compact account and select records; without it, the answer is read by hand from every raw attempt.

---

A completed or failed run is read back at a glance — per step the attempts, statuses, and time
spent, plus the run's verdict — without reading raw records. The request is what actually
happened: which steps ran how many times, which failed, which never started, and how the run
ended; the goal is one compact account and selecting records of interest without reading every
line.

1. One compact account shows per step path the attempts, statuses in order, and time spent, plus
   the run's verdict; a step that never executed shows as skipped, not as an attempt, and a run
   that died before its verdict still yields the account of what did happen.
2. Records of interest — one step, one path, every failure, or a given attempt — can be selected
   without reading every line; account and selection are plain data, printable, storable, and
   passable to other tools, and the account summarizes without re-running or repairing anything.

**Evidence.** `packages/flow/tests/test_runlog_tools.py:246` covers selection by step, path,
status, and attempt; per-path account; skipped and interrupted runs; plain-data output; and the
same over records the engine wrote.

The record itself and its completeness is (Audit a run) `CP-020`; comparing two runs is (Verify
two runs executed identically) `CP-025`. The account reports what the record holds; it does not
re-execute a step or repair a missing record.
