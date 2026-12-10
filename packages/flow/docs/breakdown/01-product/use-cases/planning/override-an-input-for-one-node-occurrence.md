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

The operator who knows exactly which call to change uses this capability to
aim one value at that occurrence while values written in code keep winning;
without it, the only edit is to change the code.

---

An operator who knows exactly which call to change asks to set a value for the
second evaluation in this run. The edited plan must reach that one call and
leave the other occurrences alone; values the flow's code writes explicitly
keep winning.

**The request** is "set tolerance to 0.7 for the second evaluation in this run."

**The goal** is that the edit reaches exactly the occurrence the operator chose
while values written explicitly in code keep winning.

**The observable outcome** is that a change aimed at the second evaluation
changes exactly that call and leaves the other evaluations untouched; an
ambiguous target, or one naming a call absent from the plan, is rejected before
the run starts; a value the code passes explicitly is never overridden, is shown
as read-only with the reason, and no edit is discarded silently; and the change
is carried by the plan, not by the code.

1. A change aimed at the second evaluation reaches only that call; the other
   evaluations keep their values.
2. An ambiguous target, or one naming a call absent from the plan, is rejected
   before the run starts.
3. A value the flow's code passes explicitly is never overridden; the plan
   shows it as read-only with the reason, and no edit is discarded silently.
4. The edit changes the plan's inputs, not the code; the run starts only after
   the edited plan is accepted.

**The evidence** is `packages/flow/tests/test_plan_document.py` — an identity-addressed
override reaches one occurrence, an incomplete or unknown identity is rejected,
an unknown node or key is rejected, and an explicit code value wins.

**Where it fits.** Setting the plan's root inputs and step policy is (Set a
flow's parameters outside the code) `CP-026`, and seeing the change before the
run is (See an override's effect before the run) `CP-034`.

**Where it strains.** It can target only an occurrence the plan already lists; a
call created by work that is only known at run time cannot be targeted.
