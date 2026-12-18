---
id: CP-025
type: capability
title: Verify two runs executed identically
summary: Same code and inputs record the same execution facts, timing and completion order do not obscure them, and verification is an ordinary external diff
date: 2026-10-14
status: current
---

# Verify two runs executed identically

## Purpose

The engineer re-running a campaign after a move or upgrade uses this capability to get execution facts that a plain comparison can verify; without it, timing, completion order, and placement noise hides whether the run really changed.

---

A re-run of the same campaign on the same code and inputs records the same execution facts; comparing two runs is an ordinary external diff. The engineer wants to know whether the re-run executed the same as before after moving or upgrading.

**The request** is "tell me whether this re-run executed the same as before."

**The goal** is execution facts that survive a plain comparison, free of timing and arrival noise, with repeated work still visible.

**The observable outcome** is that the log carries each step's execution facts — what ran, on which inputs, how many tries, and its outcome — while completion order, clock readings, durations, worker placement, and the run's own identity stay out of those facts. Two runs of the same campaign on the same code and inputs record the same execution facts; repeated identical executions stay counted as separate occurrences; the log is written by the run itself and verification never re-executes, repairs, or rewrites it.

1. Two runs of the same campaign on the same code and inputs record the same execution facts.
2. Completion order, clock readings, durations, placement, and run identity stay out of those facts, so they do not obscure the comparison.
3. Repeated identical executions remain distinct, so a changed fan-out count shows as an extra or missing occurrence.
4. Awkward results are recorded deterministically and do not create false differences.
5. The log is written by the run itself; verification is read-only and never re-executes, repairs, or rewrites a run.

**Where it fits.** The compact account is (See what a run did) `CP-024`; byte stability for reference storage is (Keep a run log byte-stable for reference storage) `CP-029`; plain external comparison is (Compare two run logs externally) `CP-085`.

**Where it strains.** Verification happens outside the engine, so the product cannot prove a difference harmless; re-running completed work is out of scope. Normal runs carry timing noise, so a clean byte comparison needs reference storage.
