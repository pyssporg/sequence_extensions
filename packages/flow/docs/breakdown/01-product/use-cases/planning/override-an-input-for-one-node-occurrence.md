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

The operator who knows exactly which call to change uses this capability to aim one value at
that occurrence while values written in code keep winning; without it, the only edit is to change
the code.

---

An operator who knows exactly which call to change asks to set a value for the second evaluation
in this run; the edited plan must reach that one call, leave other occurrences alone, and let
values the flow's code writes explicitly keep winning. The request is "set tolerance to 0.7 for
the second evaluation in this run"; the goal is that edit reaching exactly that occurrence while
explicit code values keep winning.

1. A change aimed at the second evaluation reaches only that call; other evaluations keep their
   values, and an ambiguous target or one naming a call absent from the plan is rejected before
   the run starts.
2. A value the flow's code passes explicitly is never overridden; the plan shows it as read-only
   with the reason, no edit is discarded silently, and the edit changes the plan's inputs, not the
   code; the run starts only after the edited plan is accepted.

**Evidence.** `packages/flow/tests/test_plan_document.py:178` covers an identity-addressed
override reaching one occurrence, rejection of an incomplete or unknown identity, rejection of an
unknown node or key, and an explicit code value winning.

Setting the plan's root inputs and step policy is (Set a flow's parameters outside the code)
`CP-026`; seeing the change before the run is (See an override's effect before the run) `CP-034`.
It can target only an occurrence the plan already lists; a call created by work known only at run
time cannot be targeted.
