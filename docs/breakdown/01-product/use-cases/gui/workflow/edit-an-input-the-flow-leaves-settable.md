---
id: CP-039
type: capability
title: Edit an input the flow leaves settable
summary: Change root inputs and unbound node parameters, then see the new plan
date: 2026-11-12
status: current
---

# Edit an input the flow leaves settable

## Purpose

The operator tuning a flow without touching its code uses this capability to
change settable inputs and see the new plan; without it, every adjustment
means editing and reloading the module.

---

The operator changes root inputs and node parameters the flow leaves unset,
then re-evaluates to see the new plan.

**The request** is "let me try other values without touching the flow code."

**The goal** is to tune a run from the preview.

**The observable outcome** is that the edited value shows in the parameter
editor, only the selected occurrence changes, and the plan is marked stale
until the next Evaluate reflects it.

**Where it fits.** This acts on an evaluated plan
(See the graph before anything runs) `CP-038` and precedes Execute
(Execute a flow and watch it run) `CP-040`.

**Where it strains.** A read-only value stays disabled and gives its reason,
so an edit the flow binds never applies
(No override applies silently) `REQ-001`.
