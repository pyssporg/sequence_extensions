---
id: CP-033
type: capability
title: Override an input for one node occurrence
summary: A change can be aimed at the one call the operator means while values the code writes explicitly keep winning
date: 2026-11-11
status: current
---

# Override an input for one node occurrence

## Purpose

The operator who knows exactly which call to change uses this capability to aim one value at that occurrence while values written in code keep winning; without it, the only edit is to change the code.

---

An operator who knows exactly which call to change asks to set tolerance to 0.7 for the second evaluation in this run without editing the flow's code. The request is "set tolerance to 0.7 for the second evaluation in this run"; the goal is that edit reaching exactly that occurrence while explicit code values keep winning.

**The request** is "set tolerance to 0.7 for the second evaluation in this run."

**The goal** is that the edit reaches exactly that occurrence while values the flow's code writes explicitly keep winning.

**The observable outcome** is that only the targeted occurrence receives the new value, other occurrences keep theirs, an ambiguous or absent target is refused before the run starts, and a value the code writes explicitly is never overridden.

1. A change aimed at the second evaluation reaches only that call; other evaluations keep their values.
2. An ambiguous target, one naming a call absent from the plan, or an unknown input is refused before the run starts.
3. A value the flow's code writes explicitly is never overridden; the edit is refused rather than silently ignored.
4. Editing a value changes no code; only an occurrence the plan already lists can be targeted, so work created only at run time cannot be targeted.

**Where it fits.** Setting root inputs and step policy is (Set a flow's parameters outside the code) `CP-026`; seeing the change before the run is (See an override's effect before the run) `CP-034`; what can be tuned is (See the settable inputs of a flow before a run) `CP-086`; the pre-run plan it targets is (See a flow before it runs) `CP-031`.

**Where it strains.** It can target only an occurrence the plan already lists; a call created by work known only at run time cannot be targeted.
