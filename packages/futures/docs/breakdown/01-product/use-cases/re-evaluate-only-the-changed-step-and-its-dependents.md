---
id: CP-092
type: capability
title: Re-evaluate only the changed step and its dependents
summary: After an input changes or an active change is reset on an evaluated graph, the next evaluation reruns only that step and its dependents, keeps settled upstream and unrelated branches, and lets a running attempt finish unchanged
date: 2026-12-17
status: current
---

# Re-evaluate only the changed step and its dependents

## Purpose

The engineer changing or resetting an input on a settled graph uses this capability to re-run only the affected path next time; without it, every what-if repeats the whole graph or leaves stale results.

---

Once a named input changes or an active change is reset on a graph that has already run, the caller expects the next evaluation to rerun that step and every step downstream of it while settled upstream work stays settled and unrelated branches stay untouched. A change or reset during a run is allowed: the running attempt may finish with what it started with and its result is not retroactively changed; the next evaluation applies the change to the affected path. Returned work is part of the path: a changed outer step replaces its returned inner graph instead of leaving a stale connection. After a cancelled attempt, a new input runs cleanly, and a stale result from an earlier evaluation cannot settle the new result.

**The request** is "after changing this input or resetting this override, rerun on the next evaluation only the step and the steps that depend on it, not the settled work before it."

**The goal** is a selective re-evaluation on the next evaluation of the changed step and its downstream dependents, with settled upstream reused, unrelated branches untouched, a running attempt finishing unchanged, and stale results unable to overwrite the new value.

**The observable outcome** is that the next evaluation runs only the changed step and its downstream dependents while settled upstream stays settled; unrelated branches keep their results; a running attempt finishes with what it started with; a later read yields the new value without a stale earlier result overwriting it; a changed outer step replaces its returned inner graph; and a cancelled attempt runs cleanly on a new input.

1. After a change to a step or a reset of an active change on a run graph, the next evaluation runs only that step and its downstream dependents; settled upstream work is kept and does not run a second time.
2. Unrelated branches keep their results and do not run again.
3. A later result read yields the new value; a stale result from the earlier evaluation cannot overwrite it.
4. A change or reset during a run is allowed: the running attempt may finish with what it started with and its result, and the next evaluation applies the change to the affected path.
5. A changed outer step that returns an inner graph replaces the old inner graph without a stale connection, and after a cancelled attempt a new input runs cleanly.

**Where it fits.** Changing the input that starts this re-evaluation is (Change or reset one input of a built step) `CP-091`; evaluating the graph is (Evaluate a dependency graph) `CP-066`; a changed outer step returning work is (Forward a pending result from a step) `CP-067`; reading the new value is (Bound and inspect a result) `CP-068`; seeing the refreshed shape is (Inspect a graph's shape and connections) `CP-088`.

**Where it strains.** Re-evaluation is tied to the next evaluation: until then, a read may still see the previous settled result. Only steps connected to the changed step rerun; a changed step with no downstream reruns alone. Every change reruns the affected path even when the supplied value equals the old one. A no-longer-active default reset is a baseline restore. The previous result is replaced rather than kept as history. Fixing a failed step and re-running only its path is not yet promised.
