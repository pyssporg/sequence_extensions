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

**The observable outcome** is that the inspection reflects the new parameter, restoring it returns the declared value, and results computed from the old value do not survive.

1. Changing a parameter clears results computed from its old value and updates the nested work it controls.
2. The same code and parameter always produce the same inspection.
3. Restoring the parameter clears the substituted value, returns the declared value, and leaves results that did not depend on it untouched.
4. Steps that depended on cleared work wait again rather than reuse it.
5. A parameter that only reaches an unopened step cannot be observed.

**The evidence** is that the public inspection path is not yet built, so no test yet proves re-inspection.

**Where it fits.** It extends (Inspect a flow before a run) `CP-045` and uses (Control what an inspection may execute) `CP-049`.

**Where it strains.** A parameter that only affects an unopened step cannot be observed.
