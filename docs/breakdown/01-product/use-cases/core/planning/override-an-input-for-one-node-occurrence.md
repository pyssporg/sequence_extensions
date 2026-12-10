---
id: CP-033
type: capability
title: Override an input for one node occurrence
summary: A change can target the one call the operator means, or every call of that step name; values the code writes explicitly keep winning
date: 2026-11-11
status: current
---

# Override an input for one node occurrence

## Purpose

An operator who knows exactly which call to change uses this capability to aim
one value at that occurrence, or at every occurrence of the name, while values
written in code keep winning; without it, the only edit is to change the code.

---

An operator who knows exactly which call to change asks to set a value for the
second evaluation in this run. The edited plan must reach that one call and
leave the other occurrences alone, or reach every evaluation when the operator
names only the step; values the flow's code writes explicitly keep winning
either way.

**The request** is "set tolerance to 0.7 for the second evaluation in this run."

**The goal** is that the edit reaches exactly the occurrence the operator chose,
or every occurrence of that step when none is chosen, while values written
explicitly in code keep winning.

**The observable outcome** is that a change aimed at the second evaluation
changes exactly that call and leaves the other evaluations untouched; a change
that names only the step changes every occurrence of that name; a target that
leaves out either the step or the occurrence, or names a call absent from the
plan, is rejected before the run starts; and a value the code passes explicitly
is never overridden.

1. A change aimed at the second evaluation reaches only that call; the other
   evaluations keep their values.
2. A change that names only the step reaches every occurrence of that name.
3. A target that leaves out either the step or the occurrence, or names a call
   absent from the plan, is rejected before the run starts.
4. A value the flow's code passes explicitly is never overridden, is shown read-only with a reason, and no edit is discarded silently.
5. The edit changes the plan's inputs and settings, not the code; the run starts
   only after the edited plan is accepted.

**The evidence** is `tests/flow/test_plan_document.py`.

**Where it fits.** This leaf owns the per-occurrence tuning need: one change
lands on one call, and the name-wide form remains available. Setting the plan's
run options and step defaults is (Set a run's parameters outside the code)
`CP-026`, and seeing the change before the run is (See an override's effect
before the run) `CP-034`.

**Where it strains.** It can target only an occurrence the plan already lists; a
call created by work that is only known at run time cannot be targeted.
