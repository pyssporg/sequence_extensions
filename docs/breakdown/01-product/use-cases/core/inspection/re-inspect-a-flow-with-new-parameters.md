---
id: CP-051
type: capability
title: Re-inspect a flow with new parameters
summary: Work created by a parameter and cheap values update before the expensive run
date: 2026-12-09
status: current
---

# Re-inspect a flow with new parameters

## Purpose

The program author choosing a configuration uses this capability to see a parameter's effect on the flow first; without it, the choice is made without seeing the work it creates.

---

A caller changes a settable parameter and inspects again; the work the parameter creates and the cheap values update the same way every time before the expensive run.

**The request** is "what does this parameter do to the flow?"

**The goal** is to choose a configuration, or restore a parameter to its declared value, before committing to the run.

**The observable outcome** is that the inspection reflects the new parameter, restoring it returns the declared value, and the expensive steps stay unrun.

1. Changing a parameter updates the nested work it controls.
2. The same code and parameter always produce the same inspection.
3. Restoring the parameter returns the declared value and the original work.
4. Expensive steps stay unrun throughout.
5. A parameter that only reaches an unopened step cannot be observed.

**The evidence** is that the public inspection path is not yet built, so no test yet proves re-inspection.

**Where it fits.** It extends (Inspect a flow before a run) `CP-045`, uses (Control what an inspection may execute) `CP-049`, and relies on (Discard work an input change invalidates) `CP-060` to clear results from the old value.

**Where it strains.** A parameter that only affects an unopened step cannot be observed.
