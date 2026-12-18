---
id: CP-084
type: capability
title: Set a run's inputs in the browser
summary: Set flow inputs and step values the plan exposes without editing code; code-bound values stay protected
date: 2026-12-14
status: current
---

# Set a run's inputs in the browser

## Purpose

The operator preparing a run uses this capability to set the flow's inputs and the step values the plan exposes, so the flow runs on their values; without it, only the defaults baked into code apply.

---

The operator preparing a run needs to set the values the run should use without editing Python. Flow inputs and the values of exposed step occurrences can be set from the plan; a value the flow code binds cannot be changed and shows why, and a change to one occurrence leaves its siblings alone.

**The request** is "let me set the values this run should use."

**The goal** is to make the plan carry the operator's values for the flow's inputs and for the step occurrences the plan exposes, without changing the flow's code.

**The observable outcome** is that flow inputs and step values show their type, default, and whether they are required; a changed value updates the plan and reaches the run; a value the flow code binds cannot be overridden and shows the reason; a required input left empty stops planning and names the input; and an edit affects one occurrence only.

1. Flow inputs are readable with their type, default, and required mark; an empty required value stops planning and names the input.
2. An exposed step occurrence shows its values, and an edit changes that occurrence only; its siblings keep their values.
3. A value the flow code binds cannot be changed and shows the reason.
4. An edited value is carried in the plan and reaches the run; an unchanged value is not recorded as an edit.

**Where it fits.** It sits after (Pick a flow to run) `CP-083` has named the flow and its starting point, and before (Start a run and read its verdict) `CP-085`. It edits the plan (See the plan as a graph) `CP-038` presents, and the policy changes that share the same plan are (Tune per-node policy for one plan occurrence) `CP-086`; live progress after the start is (Watch a run while it runs) `CP-062`.

**Where it strains.** Only values the plan exposes can be set: a gather step carries no parameters, an unsupported value stays fixed with a note, and an edit whose occurrence no longer exists after re-planning is skipped with a warning rather than applied to same-named siblings. Warnings appear in their own list rather than beside the value, so a dropped edit can be missed until after planning.
