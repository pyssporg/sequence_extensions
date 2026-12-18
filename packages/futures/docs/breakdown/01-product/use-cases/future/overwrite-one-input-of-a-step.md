---
id: CP-091
type: capability
title: Overwrite one input of a step
summary: Overwrite one named input of one step occurrence without disturbing siblings; resetting restores the baseline, and both invalidate the stored outcome until the next run or evaluation.
date: 2026-12-18
status: current
---

# Overwrite one input of a step

## Purpose

The engineer holding a built step uses this capability to overwrite one named input of one occurrence without rebuilding the graph; without it, every variation rebuilds the graph or overwrites all inputs.

---

A built step may need one named input overwritten without rebuilding it or replacing its others. An overwrite targets one occurrence; other inputs and connections stay unchanged, a reset returns the input to its construction baseline, and a running attempt keeps the inputs it started with. An overwrite or reset invalidates the step's stored outcome and failure origin, so a read before the next run or evaluation reports no current result rather than the earlier one.

**The request** is "overwrite this named input of this step, keeping its other inputs."

**The goal** is one occurrence's named input overwritten, or reset to baseline, with siblings untouched, the stored outcome cleared, and the next evaluation using the new state.

**The observable outcome** is that a caller can overwrite or reset one occurrence's input without disturbing siblings or shared upstream, while a running attempt keeps its start inputs, the stored outcome is cleared until then, and the next run or evaluation uses the new state.

1. Overwriting a named input replaces it for that occurrence while other inputs and connections stay unchanged; an unknown name is refused unchanged.
2. Resetting clears the overwrite, returning the input to its construction baseline and restoring its baseline dependency.
3. One occurrence changes, so siblings and shared upstream keep their inputs.
4. A running attempt keeps the inputs it started with; the next run or evaluation uses the new state.
5. Overwrites and resets apply before, during, or after a run; each invalidates the step's stored outcome and failure origin, so a read before the next run or evaluation reports no current result rather than the earlier one.

**Where it fits.** Passing a future as an input is (Pass a future as an input to a step) `CP-094`; evaluating it is (Evaluate a dependency graph) `CP-066`; reading it is (Wait for and inspect a step's own result) `CP-068`; re-evaluation is (Re-evaluate only changed steps and dependents) `CP-092`; clearing its run state is (Reset a step's run state) `CP-101`.

**Where it strains.** An overwrite addresses one named input, not wholesale replacement. Object contents stay caller-owned: mutations are visible and not copied. An overwrite or reset during a run takes effect on the next execution or evaluation, and the prior stored result is discarded rather than retained.
