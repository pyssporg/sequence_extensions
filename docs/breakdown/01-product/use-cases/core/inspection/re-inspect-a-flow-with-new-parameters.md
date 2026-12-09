---
id: CP-051
type: capability
title: Re-inspect a flow with new parameters
summary: Fan-out and cheap values update before the expensive run
date: 2026-12-09
status: current
---

# Re-inspect a flow with new parameters

## Purpose

The program author choosing a configuration uses this capability to see a parameter's effect on the graph first; without it, the choice is made without seeing the fan-out it creates.

---

A caller changes a settable parameter and re-inspects; the fan-out and cheap values update deterministically before the expensive run.

**The request** is "what does this parameter do to the graph?"

**The goal** is to choose a configuration, or restore a parameter to its declared value, before committing to the run.

**The observable outcome** is that the inspection reflects the new parameter, restoring it returns the declared value, and the expensive nodes stay unexecuted.

**Where it fits.** It extends (Inspect a flow before a run) `CP-045` and uses (Control what an inspection may execute) `CP-049`.

**Where it strains.** A parameter that only affects an unresolved node cannot be observed.
