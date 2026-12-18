---
id: CP-034
type: capability
title: See an override's effect before the run
summary: Comparing the current plan with the same flow's plan carrying a change shows every reached step's old and new value and the steps left unchanged
date: 2026-11-11
status: current
---

# See an override's effect before the run

## Purpose

An operator deciding whether a change is safe uses this capability to see which steps the change reaches and what each receives before the run; without it, the only proof is to run it and inspect the result.

---

An operator deciding whether a change is safe asks which steps the change reaches and what each will receive; comparing the current plan with the same flow's plan with the change reveals each reached step, its old value, its new value, and the steps the change does not touch.

**The request** is "what will this change reach before I run it?"

**The goal** is a comparison of the current plan and the same flow's plan with the change, showing every reached step's old and new value and the unchanged steps.

**The observable outcome** is that the comparison shows every step the change reaches, the old value and new value for each changed input, and steps the change does not reach as unchanged.

1. Every reached step appears with the old value and new value for each changed input; steps the change does not reach appear unchanged.
2. The same flow, inputs, and change give the same comparison every time.
3. The old value is the plan's current value or default, not a value from an earlier run.

**Where it fits.** It compares (See a flow before it runs) `CP-031` plans before and after (Override an input for one node occurrence) `CP-033`, using (Diff two plan exports) `CP-035`; completed-run comparison is (Verify two runs executed identically) `CP-025`.

**Where it strains.** The old value is the current value or default, never a past run's value, so the comparison cannot promise what a previous run produced.
