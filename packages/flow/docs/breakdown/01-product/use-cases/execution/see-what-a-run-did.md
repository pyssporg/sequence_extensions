---
id: CP-024
type: capability
title: See what a run did
summary: A finished or failed run reads back as a compact per-step account of what ran, what failed, what never started, and how it ended, with records selectable and plain
date: 2026-10-14
status: current
---

# See what a run did

## Purpose

The engineer asking what a finished or failed run actually did uses this capability to read one compact account and narrow to records of interest; without it, the answer is read by hand from every raw attempt.

---

A finished or failed run is read back at a glance — per step the tries, outcomes, and time spent, plus the run's verdict — without reading every raw record. Sometimes the engineer needs only one step, one location in the step tree, every failure, or one try.

**The request** is "tell me what actually happened — and let me look at just the records I care about."

**The goal** is one compact account of the run plus selection of records of interest without reading every line.

**The observable outcome** is that one compact account shows per step how many tries ran, their outcomes in order, and time spent, plus the run's verdict; a step that never executed shows as skipped, not as a try; a run that stopped before its verdict still yields the account of what did happen. Records of interest can be narrowed by step, location, failure, or try; account and selection are plain data; reading and summarizing never re-execute a step or repair a missing record.

1. One compact account reports per step the tries that ran, their outcomes in order, time spent, and the run's verdict.
2. A step that never executed appears as skipped, not as a try; a run that stopped before its verdict still yields the account of what did happen.
3. Records of interest can be narrowed by step, location in the step tree, failure, or try without reading every line.
4. The account and selected records are plain data that can be printed, stored, passed to other tools, or exported.
5. Reading and summarizing report only what the record holds; they never re-execute a step or repair a missing record.

**Where it fits.** The record itself and its completeness are (Audit a run) `CP-020`; comparing two runs is (Verify two runs executed identically) `CP-025`.

**Where it strains.** The account reports what the record holds; it does not re-execute a step, repair a missing record, or judge whether an outcome was correct. Selection covers recorded facts only; more specialized analysis is external tooling. Optional payload sidecars stay beside the log and are referenced from the records rather than included in the compact account.
