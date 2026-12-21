---
id: CP-025
type: capability
title: Verify two runs executed identically
summary: Same code and inputs record the same execution facts, timing and completion order do not obscure them, and verification is an ordinary external diff over plain logs
date: 2026-10-14
status: current
---

# Verify two runs executed identically

## Purpose

The engineer re-running a campaign after a move or upgrade uses this capability to get execution facts that a plain comparison can verify; without it, timing, completion order, and placement noise hides whether the run really changed.

---

A re-run of the same campaign on the same code and inputs records the same execution facts, and comparing two runs is an ordinary external diff. Each log is plain JSON lines, printable, storable, and exportable, so the reviewer's ordinary diff tool compares them; the product ships no comparison feature and never decides for the caller whether a difference matters.

**The request** is "tell me whether this re-run executed the same as before."

**The goal** is execution facts that survive a plain comparison, free of timing and arrival noise, with repeated work still visible.

**The observable outcome** is that the log carries each step's execution facts — what ran, on which inputs, how many tries, and its outcome — while completion order, clock readings, durations, worker placement, and the run's own identity stay out of those facts. Two runs of the same campaign on the same code and inputs record the same execution facts; repeated identical executions stay counted as separate occurrences; identical reference logs compare clean; and the log is written by the run itself, so verification never re-executes, repairs, or rewrites it.

1. Two runs of the same campaign on the same code and inputs record the same execution facts.
2. Completion order, clock readings, durations, placement, and run identity stay out of those facts, so they do not obscure the comparison.
3. Repeated identical executions remain distinct, so a changed fan-out count shows as an extra or missing occurrence.
4. Each log is plain JSON lines that an ordinary external diff tool compares; the product ships no comparison feature and never decides for the caller whether a difference matters; identical reference logs compare clean.
5. The log is written by the run itself; verification is read-only and never re-executes, repairs, or rewrites a run.

**Where it fits.** The compact account is (See what a run did) `CP-024`; byte stability for reference storage, including awkward values, is (Keep a run log byte-stable for reference storage) `CP-029`.

**Where it strains.** Verification happens outside the engine, so the product cannot prove a difference harmless; re-running completed work is out of scope. Normal runs carry timing noise, so a clean byte comparison needs reference storage.
