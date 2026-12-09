---
id: CP-034
type: capability
title: See an override's effect before the run
summary: A before/after view — which nodes an override reaches and what each receives — from re-planning and comparing the plan documents
date: 2026-11-11
status: current
---

# See an override's effect before the run

## Purpose

An operator deciding whether a change is safe uses this capability to see which
nodes an override reaches and what each receives, by re-planning and comparing
plan documents.

---

An operator deciding whether a change is safe asks: "show me which nodes this
override reaches and what each will receive." The answer is a before/after
view: each changed node, its old value, its new value; unchanged nodes visibly
unchanged.

**The request** is "show me which nodes this override reaches and what each will
receive."

**The goal** is a before/after view: each changed node, its old value, its new
value; unchanged nodes visibly unchanged.

**The observable outcome** is that re-planning with the override produces a plan
document that differs from the baseline exactly where the override lands. The
before/after comparison shows the old and new value per changed input. The
comparison is deterministic: same flow and inputs, same result.

**The evidence** is `tests/flow/test_plan_document.py`.

**Where it fits.** This leaf owns the pre-run safety need: see exactly what a
change will do before committing to it.

**Where it strains.** Diffing completed runs is
(Verify two runs executed identically) `CP-025`. The "old value" being the
default, not a past run's value is
(Build-mode plan pass: pre-execution flow graph for non-programmers) `IMP-023`
cost.
