---
id: CP-031
type: capability
title: See a flow before it runs
summary: The complete pre-run shape — steps, run order, copies, dependencies, and policy — as one plan that exports as stable text; nothing executed and no run record written
date: 2026-11-13
status: current
---

# See a flow before it runs

## Purpose

A non-programmer handed a predefined campaign uses this capability to see the run's full shape before it starts; without it, the only way to learn what will run is to start it.

---

A non-programmer handed a predefined campaign asks what the run will do before it starts: which steps, in what order, how many copies of each, what each waits on, and what policy applies. The answer is one plan describing the whole shape; it is a description, not a run: producing it executes no step, touches no run data, and writes no run record.

**The request** is "show me the whole shape of this run before it starts, and let me compare it with another plan."

**The goal** is a complete picture of the run with no step executed, no run data touched, no record written, and a stable text export for ordinary comparison.

**The observable outcome** is that one plan lists every step the run would take in run order, with the policy that will apply, what each step waits on, and how many copies of a repeated step will run. The plan exports as stable text in the same published format, so an ordinary diff shows added, removed, or rewired steps and changed values; two identical plans produce no difference, and a change only inside a step's work does not appear.

1. Every scheduled step appears in run order with its applicable policy, what it waits on, and its copy count.
2. Two plans built from the same flow and inputs are the same.
3. The plan exports as stable text in the same published format; an ordinary diff shows added, removed, or rewired steps and changed values, identical plans produce no difference, and a change only inside a step's work does not appear.
4. Producing the plan runs no step's work, touches no run data, and leaves no run record.
5. The plan describes one run for the inputs it was given; the product provides plans, not the comparison, and changing inputs can change the shape.

**Where it fits.** It sits before execution; what can be tuned is (See the settable inputs of a flow before a run) `CP-086`, choosing a value and previewing its effect is (Override an input for one node occurrence) `CP-033`, and the executed truth after a run is (See what a run did) `CP-024`.

**Where it strains.** The plan is only as complete as the work the inputs determine; a run can reveal work the pre-run plan did not show. The product does not decide what counts as added versus moved, offers no semantic step matching, and leaves formatting noise to the reviewer's diff tool.
