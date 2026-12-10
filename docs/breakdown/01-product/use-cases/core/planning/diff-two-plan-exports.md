---
id: CP-035
type: capability
title: Diff two plan exports
summary: A reviewer can export two plans as text and compare them with an ordinary diff tool; the engine provides the plans, not the comparison
date: 2026-12-10
status: current
---

# Diff two plan exports

## Purpose

A reviewer comparing a flow before and after a change uses this capability to
diff two exported plan documents with ordinary text tools; without a stable
export, the comparison is guesswork.

---

A reviewer comparing a flow before and after a change exports both plans as text
and compares them with the ordinary diff tool they already use. The engine
guarantees the plan and its readable text; it does not compute the comparison.

**The request** is "show what changed: added, removed, or re-wired steps and
changed defaults."

**The goal** is to compare the two exported plan texts with the reviewer's
existing diff tool.

**The observable outcome** is that both plans export as readable text in the
same published format; an ordinary text comparison reports added, removed, or
re-wired steps and changed values; identical plans produce no difference; and
the product does not decide what counts as added versus moved.

1. Both plans export as readable text in the same published format.
2. An ordinary diff reports added, removed, or re-wired steps and changed
   values.
3. Two identical plans produce no difference.
4. The comparison is only as stable as the text order; the product provides no
   semantic step matching, so formatting noise belongs to the reviewer's tool.
5. A change made only inside a step's work does not appear, because the plan
   stops at the step; run comparison is (Verify two runs executed identically)
   `CP-025`.

**The evidence** is `tests/flow/test_plan_document.py`: the plan's exportable
shape and determinism are covered, while the diff itself is the reviewer's tool,
so no diff behaviour is tested.

**Where it fits.** It uses (See a flow before it runs) `CP-031` for each plan;
(See an override's effect before the run) `CP-034` produces the changed plan,
and completed-run comparison is (Verify two runs executed identically) `CP-025`.

**Where it strains.** The diff is only as stable as the text order; the product
provides no semantic step matching, so formatting noise is the reviewer's tool's
concern.
