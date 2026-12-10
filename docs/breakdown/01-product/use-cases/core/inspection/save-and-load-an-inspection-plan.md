---
id: CP-055
type: capability
title: Save and load an inspection plan
summary: Persist the opened scope, inputs, and step settings; restore them later
date: 2026-12-10
status: current
---

# Save and load an inspection plan

## Purpose

The program author resuming an inspection uses this capability to save its plan and load it in another process; without it, the chosen scope and inputs are lost.

---

A caller saves the inspected flow as a plan and later rebuilds it from that plan in another process. The plan is the portable inspection state: which steps were opened, the inputs, and the settings each step will run with. It carries no inspection values. Loading rebuilds a partial inspection, and re-opening runs only the steps the saved plan had opened. A later run ignores the saved scope and executes every step.

**The request** is "save this inspection so I can load it later."

**The goal** is to resume the chosen inspection without deciding every step again.

**The observable outcome** is that a plan file round-trips the opened scope, the inputs, and per-step settings; loading it rebuilds the inspection; a run executes every step and reuses no inspection value.

1. The saved plan records which steps were opened, the inputs, and per-step settings.
2. It carries no inspection values.
3. Loading it in another process rebuilds the same inspection.
4. Re-opening runs only the steps the plan had opened.
5. A later run ignores the saved scope and executes every step.

**The evidence** is that the public inspection path is not yet built, so no test yet proves that a saved plan round-trips.

**Where it fits.** It applies to (Inspect a flow before a run) `CP-045`, (Control what an inspection may execute) `CP-049`, and (Re-inspect a flow with new parameters) `CP-051`; the browser writes the plan as a file.

**Where it strains.** A saved plan can drift from the code, a step left unopened stays unopened, and the plan is neither a run record nor a snapshot of values.
