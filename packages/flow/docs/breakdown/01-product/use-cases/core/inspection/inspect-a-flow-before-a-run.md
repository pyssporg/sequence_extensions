---
id: CP-045
type: capability
title: Inspect a flow before a run
summary: Structure, nested work, cheap values, and what still waits before a run
date: 2026-12-09
status: current
---

# Inspect a flow before a run

## Purpose

The program author deciding whether to spend a run uses this capability to see the flow's shape, nested work, and cheap values first; without it, the decision rests on the root graph alone.

---

A caller inspects a flow before running it and receives the reachable structure, the work created inside cheap steps several levels deep, and the values those steps produce. Inspection stops at an expensive step that has not run and reports what that step waits for, without inventing a value. Every value shown during inspection is marked as an inspection-time estimate, so it is not mistaken for the run's result.

**The request** is "show me what this flow does before I spend a run."

**The goal** is to judge shape, nested work, and cheap values without running the expensive steps or producing a run record.

**The observable outcome** is that the caller sees the structure several levels deep and the values of cheap steps; a step that cannot run yet names the dependency it waits on; a later run recomputes every value and writes the record the inspection did not.

1. Nested work created inside cheap steps appears several levels deep.
2. A step that has not run is reported with its unmet dependency, never a made-up value; a whole-flow answer says whether every step has a value.
3. Inspection produces no run record.
4. A later full run produces its own values and its own run record, never reusing an inspection value.

**The evidence** is that the public inspection path is not yet built, so no test yet proves this behaviour.

**Where it fits.** It is used before a run; a graphical view of the shape is (See the plan as a simple graph) `CP-038`, and what the inspection may open is (Control what an inspection may execute) `CP-049`.

**Where it strains.** An unopened expensive step hides its inner work, and an impure step can differ from the later run.
