---
id: CP-045
type: capability
title: Inspect a flow before a run
summary: Nested work, cheap values, the opened scope, changed parameters, and a saved inspection plan before the run, without a run record
date: 2026-12-09
status: current
---

# Inspect a flow before a run

## Purpose

The program author deciding whether to spend a run uses this capability to see the flow's nested work and cheap values first; without it, the decision rests on the flow's top level alone.

---

A caller inspects a flow before running it and receives the work created inside cheap steps several levels deep and the values those steps produce. Inspection stops at an expensive step that has not run and reports what that step waits for, without inventing a value. Every value shown during inspection is marked as an inspection-time estimate, so it is not mistaken for the run's result.

Only steps declared cheap and side-effect-free enough, or one chosen step together with its prerequisites, open during inspection; every other step stays closed. The declaration is trusted, so a wrongly declared step runs its side effects. Changing a parameter updates the nested work it controls and the cheap values, removes results computed from the old value, and restoring the parameter shows the declared value again. A saved inspection plan records the opened scope, inputs, and per-step settings and carries no inspection values, so a later session can restore the same inspection.

**The request** is "show me what this flow does before I spend a run, open only the work I allow, and let me change a parameter or save the inspection."

**The goal** is to judge nested work and cheap values without running unopened expensive steps or producing a run record.

**The observable outcome** is that the caller sees nested work several levels deep and the values of cheap steps; a step that cannot run yet names the dependency it waits on; only declared-safe or chosen steps open; and a later run recomputes every value and writes the record the inspection did not.

1. Nested work created inside cheap steps appears several levels deep; a step that has not run is reported with its unmet dependency, never a made-up value.
2. Only steps declared safe, or one chosen step together with its prerequisites, open; every other step stays closed, and the declaration is trusted so a wrongly declared step runs its side effects.
3. Changing a parameter updates the nested work it controls and the cheap values and removes results computed from the old value; restoring it shows the declared value again, and a parameter reaching only an unopened step stays hidden until that step opens.
4. Saving an inspection plan records the opened scope, inputs, and per-step settings and carries no inspection values; loading it later restores the same inspection.
5. Inspection produces no run record; a later full run produces its own values and record, never reusing an inspection value, and the same code and parameter give the same inspection.

**Where it fits.** Inspecting and validating a declared graph is the futures package's (Inspect and validate a graph) capability; this capability exposes the flow's nested work, cheap values, opened scope, parameter changes, and saved inspection plan before the run. It is used before a run; a graphical view of the shape belongs to the browser; the pre-run execution plan is (See a flow before it runs) `CP-031`; the complete record is (Audit a run) `CP-020`.

**Where it strains.** An unopened expensive step hides its inner work and any parameter that reaches only inside it, and an impure step can differ from the later run. The declaration is trusted, so the inspector carries the side-effect risk; a saved plan can drift from the code and is neither a run record nor a snapshot of values.
