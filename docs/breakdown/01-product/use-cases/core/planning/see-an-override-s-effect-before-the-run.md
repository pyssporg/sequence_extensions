---
id: CP-034
type: capability
title: See an override's effect before the run
summary: A before/after view — which steps a change reaches and what each receives — from producing the plan again and comparing the two plans
date: 2026-11-11
status: current
---

# See an override's effect before the run

## Purpose

An operator deciding whether a change is safe uses this capability to see which
steps the change reaches and what each receives before the run; without it, the
only proof is to run it and inspect the result.

---

An operator deciding whether a change is safe asks which steps the change
reaches and what each will receive. Producing the plan again with the change
gives a second plan; comparing it with the baseline shows each changed step, its
old value, its new value, and the steps the change does not touch.

**The request** is "show me which steps this override reaches and what each will
receive."

**The goal** is two plans, produced from the same flow and inputs, whose
comparison shows every step the change reaches: its old value, its new value,
and the steps that stay unchanged.

**The observable outcome** is that producing the plan again with the change
yields a second plan; comparing it with the baseline shows the old and new value
per changed input, and unchanged steps appear unchanged; the same flow, inputs,
and change give the same pair of plans.

1. Producing the plan again with the change shows every step the change reaches.
2. For each changed input, both the old value and the new value are visible.
3. Steps the change does not reach appear unchanged.
4. The same flow, inputs, and change give the same pair of plans every time.
5. The old value is the plan's current value or default, not a value from an
   earlier run; comparing completed runs is (Verify two runs executed
   identically) `CP-025`.

**The evidence** is `tests/flow/test_plan_document.py`.

**Where it fits.** This leaf owns the pre-run safety need: see exactly what a
change will do before committing to it. The plan it compares is (See a flow
before it runs) `CP-031`, and the change it shows is (Override an input for one
node occurrence) `CP-033`.

**Where it strains.** The old value is the plan's current value or default,
never a past run's value, so the view cannot promise what a previous run
produced.
