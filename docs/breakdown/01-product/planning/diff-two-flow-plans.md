---
id: CP-035
type: capability
title: Diff two flow plans
summary: A plain-data diff of two plan documents — added, removed, or re-wired nodes and changed defaults; identical plans compare equal
date: 2026-11-11
status: current
---

# Diff two flow plans

## Purpose

A reviewer comparing a flow before and after a code or input change uses this
capability to see added, removed, or re-wired nodes and changed defaults as a
plain-data diff of two plans.

---

A reviewer comparing a flow before and after a code or input change asks: "show
what changed: added, removed, or re-wired nodes, changed defaults." The answer
is a plain-data diff of the two plans; identical plans compare equal.

**The request** is "show what changed: added, removed, or re-wired nodes,
changed defaults."

**The goal** is a plain-data diff of the two plans; identical plans compare
equal.

**The observable outcome** is that the diff reports added, removed, or re-wired
nodes and changed defaults, as plain data. Two identical plan documents diff to
"equal" with no changes. The diff is deterministic: the same pair of plans
gives the same result.

**The evidence** is `tests/flow/test_plan_document.py`.

**Where it fits.** This leaf owns the plan-comparison need: see what changed
between two plans of the same flow.

**Where it strains.** Diffing completed runs is
(Verify two runs executed identically) `CP-025`. Stable node identity across
reordering is an open strain, tracked in
(Build-mode plan pass: pre-execution flow graph for non-programmers) `IMP-023`.
