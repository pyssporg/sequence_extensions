---
id: CP-034
type: capability
title: See an override's effect before the run
summary: A before/after view — which steps a change reaches and what each receives — set against the current plan
date: 2026-11-11
status: current
---

# See an override's effect before the run

## Purpose

An operator deciding whether a change is safe uses this capability to see which steps the change
reaches and what each receives before the run; without it, the only proof is to run it and
inspect the result.

---

An operator deciding whether a change is safe asks which steps the change reaches and what each
will receive; the changed plan shown against the current plan reveals each reached step, its old
value, its new value, and the steps the change does not touch. The request is that view; the goal
is a comparison of the current plan and the same flow's plan with the change, showing every
reached step's old and new value and the unchanged steps.

1. The comparison shows every step the change reaches, the old value and new value for each
   changed input, and steps the change does not reach as unchanged.
2. The same flow, inputs, and change give the same comparison every time.
3. The old value is the plan's current value or default, not a value from an earlier run;
   comparing completed runs is (Verify two runs executed identically) `CP-025`.

**Evidence.** `packages/flow/tests/test_plan_document.py:178` covers the plan comparison.

This leaf owns the pre-run safety need: see exactly what a change will do before committing; the
plan it compares is (See a flow before it runs) `CP-031`, and the change it shows is (Override an
input for one node occurrence) `CP-033`. The old value is the current value or default, never a
past run's value, so the view cannot promise what a previous run produced.
