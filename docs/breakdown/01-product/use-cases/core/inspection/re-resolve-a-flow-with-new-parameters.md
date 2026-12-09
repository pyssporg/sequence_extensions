---
id: CP-051
type: capability
title: Re-resolve a flow with new parameters
summary: Fan-out and cheap values update before the expensive run
date: 2026-12-09
status: current
---

# Re-resolve a flow with new parameters

## Purpose

The program author choosing a configuration uses this capability to see a
parameter's effect on the graph first; without it, the choice is made
without seeing the fan-out it creates.

---

A caller re-runs the overview with different parameters on cheap nodes and
sees how the fan-out and values change before the expensive run.

**The request** is "what does this parameter do to the graph?"

**The goal** is to choose a configuration before committing to the run.

**The observable outcome** is that the overview changes deterministically
with the parameter while the expensive nodes stay unexecuted.

**Where it fits.** It extends (Inspect a flow before a run) `CP-045`.

**Where it strains.** A parameter that only affects an unresolved node
cannot be observed, and no engine capability exists yet.
