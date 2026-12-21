---
id: CP-033
type: capability
title: Override an input for one node occurrence
summary: A change can be aimed at the one call the operator means while values the code writes explicitly keep winning, and its effect can be previewed before the run
date: 2026-11-11
status: current
---

# Override an input for one node occurrence

## Purpose

The operator who knows which call to change uses this capability to aim one value at that occurrence, keep explicit code values winning, and see the change before the run; without it, the only edit is to change the code.

---

An operator who knows exactly which call to change asks to set tolerance to 0.7 for the second evaluation in this run without editing the flow's code. Before running, the operator can compare the current plan with the same flow's plan carrying the change to see what the change reaches.

**The request** is "set tolerance to 0.7 for the second evaluation in this run, and show me what that changes before I run it."

**The goal** is that the edit reaches exactly that occurrence while values the flow's code writes explicitly keep winning, with the change's effect visible before the run.

**The observable outcome** is that only the targeted occurrence receives the new value, other occurrences keep theirs, an ambiguous or absent target is refused before the run starts, and a value the code writes explicitly is never overridden. Before running, comparing the current plan with the same flow's plan carrying the change shows every reached step's old and new value for each changed input and leaves untouched steps unchanged; the old value is the current plan or default, not a past run's value; the comparison is deterministic; and the product provides plans, not a dedicated comparison.

1. A change aimed at the second evaluation reaches only that call; other evaluations keep their values, and no code is edited.
2. An ambiguous target, one naming a call absent from the plan, or an unknown input is refused before the run starts.
3. A value the flow's code writes explicitly is never overridden; the edit is refused rather than silently ignored.
4. Before the run, comparing the current plan with the changed plan shows every reached step's old and new value for each changed input while untouched steps stay unchanged, and the old value is the current plan or default, not a past run's result.
5. The same flow, inputs, and change give the same comparison every time; the product provides plans, not a dedicated comparison, and an exported plan is compared with an ordinary diff (See a flow before it runs) `CP-031`.

**Where it fits.** Setting root inputs and step policy is (Set a flow's parameters outside the code) `CP-026`; what can be tuned is (See the settable inputs of a flow before a run) `CP-086`; the pre-run plan it targets and its export are (See a flow before it runs) `CP-031`; completed-run comparison is (Verify two runs executed identically) `CP-025`.

**Where it strains.** The old value is the current plan or default, never a past run's value. It can target only an occurrence the plan already lists; a call created by work known only at run time cannot be targeted, and the comparison of exported plans belongs to an ordinary diff tool.
