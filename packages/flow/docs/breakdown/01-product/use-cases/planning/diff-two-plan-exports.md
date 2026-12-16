---
id: CP-035
type: capability
title: Diff two plan exports
summary: A reviewer can export two plans as text and compare them with an ordinary diff tool; the product provides the plans, not the comparison
date: 2026-12-10
status: current
---

# Diff two plan exports

## Purpose

A reviewer comparing a flow before and after a change uses this capability to diff two exported
plan documents with ordinary text tools; without a stable export, the comparison is guesswork.

---

A reviewer comparing a flow before and after a change exports both plans as text and compares them
with the ordinary diff tool they already use; the product provides each plan as stable text, not
the comparison. The request is what changed — added, removed, or re-wired steps and changed
defaults; the goal is to compare the exported plan texts with the reviewer's existing tool.

1. Both plans export as text in the same published format; an ordinary diff reports added,
   removed, or re-wired steps and changed values; two identical plans produce no difference.
2. The product does not decide what counts as added versus moved; the comparison is only as
   stable as the exported text, the product provides no semantic step matching, and formatting
   noise belongs to the reviewer's tool.
3. A change made only inside a step's work does not appear, because the plan stops at the step;
   run comparison is (Verify two runs executed identically) `CP-025`.

**Evidence.** `packages/flow/tests/test_plan_document.py:99` covers the plan's exportable shape
and determinism, while the diff itself is the reviewer's tool, so no diff behaviour is tested.

It uses (See a flow before it runs) `CP-031` for each plan; (See an override's effect before the
run) `CP-034` produces the changed plan, and completed-run comparison is (Verify two runs
executed identically) `CP-025`. The diff is only as stable as the exported text; the product
provides no semantic step matching, so formatting noise is the reviewer's tool's concern.
