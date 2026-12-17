---
id: CP-092
type: capability
title: Re-evaluate only the changed step and its dependents
summary: After a named argument changes or an active override is reset on a graph already evaluated, re-run only that step and its dependents on the next evaluation, keep settled upstream work, and let a running attempt finish its start-time snapshot
date: 2026-12-17
status: current
---

# Re-evaluate only the changed step and its dependents

## Purpose

The engineer changing or resetting an input on a settled graph uses this capability to re-run only the affected path next time; without it, every what-if repeats the whole graph or leaves stale results.

---

Once a step's stored arguments or change revision change, or an active override is reset, on a graph that has already run, the caller expects the next evaluation to rerun that step and every step downstream of it while settled upstream work stays settled and unrelated branches stay untouched. A reset that removes an active override counts as a change like an override itself. A change or reset during a running workflow is allowed: an attempt already running may finish with the snapshot it started with and its result is not retroactively changed; the next evaluation detects the change and reruns the affected path. Returned work is part of the path: a changed outer step replaces its returned inner graph instead of leaving a stale edge. After a cancelled attempt, a change runs cleanly next evaluation, and stale completions from an earlier revision cannot settle the new result.

**The request** is "after changing this input or resetting this override, rerun on the next evaluation only the step and the steps that depend on it, not the settled work before it."

**The goal** is a lazy selective re-evaluation on the next evaluation of the changed step and its downstream dependents, with settled upstream reused, unrelated branches untouched, a running attempt finishing its start-time snapshot, and stale results unable to overwrite the new value.

**The observable outcome** is that the next evaluation runs only the changed step and its downstream dependents while settled upstream stays settled; unrelated branches keep their results; a running attempt finishes on its start-time snapshot; a later read yields the new value without a stale earlier result overwriting it; a changed outer step replaces its returned inner graph; and a cancelled attempt runs cleanly on a new input.

1. After a change to a step or a reset of an active override on a run graph, the next evaluation runs only that step and its downstream dependents; settled upstream work is kept and does not run a second time.
2. Unrelated branches keep their results and do not run again.
3. A later result read yields the new value; a stale result from the earlier evaluation cannot overwrite it.
4. A change or reset during a running workflow is allowed: the attempt already running may finish with its start-time snapshot and result, and the next evaluation applies the change to the affected path.
5. A changed outer step that returns an inner graph replaces the old inner graph without a stale edge, and after a cancelled attempt a new input runs cleanly.

**Where it fits.** Changing the input that starts this re-evaluation is (Override one input of a built step) `CP-091`; evaluating the graph is (Evaluate a dependency graph) `CP-066`; a changed outer step returning work is (Chain a returned future) `CP-067`; reading the new value is (Bound and inspect a result) `CP-068`; seeing the refreshed shape is (Inspect a graph's shape and connections) `CP-088`.

**Where it strains.** Re-evaluation is lazy and tied to the next evaluation: until then, a read may still see the previous settled result. Only steps connected to the changed step rerun; a changed step with no downstream reruns alone. Every override counts as a change and reruns the affected path even when the supplied value equals the old one. A reset that removes an active override counts as a change like an override; a no-longer-active default reset is a baseline restore. The previous result is replaced rather than kept as history. Fixing a failed step and re-running only its path follows the same mechanism but is not yet promised.
