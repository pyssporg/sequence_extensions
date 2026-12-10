---
id: CP-035
type: capability
title: Diff two plan exports
summary: Export two plans as JSON text and diff them with ordinary text tools; the engine ships no diff function
date: 2026-12-10
status: current
---

# Diff two plan exports

## Purpose

A reviewer comparing a flow before and after a change uses this capability to diff two exported plan documents with ordinary text tools; without a stable export, the comparison is guesswork.

---

A reviewer comparing a flow before and after a change exports both plans as JSON text and diffs them with ordinary text tools. The engine guarantees the plan document; it does not compute the diff.

**The request** is "show what changed: added, removed, or re-wired nodes and changed defaults."

**The goal** is to compare the two exported plan texts with the reviewer's existing diff tool.

**The observable outcome** is two JSON plan documents; a standard text diff reports added, removed, or re-wired nodes and changed values, and identical documents produce no diff.

**The evidence** is the plan document shape and JSON export tests (`tests/flow/test_plan_document.py`); no diff function is tested because none exists.

**Where it fits.** It uses (See a flow before it runs) `CP-031` for each plan; (See an override's effect before the run) `CP-034` produces the changed plan, and completed-run comparison is (Verify two runs executed identically) `CP-025`.

**Where it strains.** The diff is only as stable as the text order; the engine provides no semantic node matching, so formatting noise is the reviewer's tool's concern.
