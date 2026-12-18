---
id: CP-092
type: capability
title: Re-evaluate only changed steps and dependents
summary: After a change or reset on an evaluated graph, the next evaluation reruns only that step and its dependents, keeps settled upstream and unrelated branches, replaces its returned inner graph, and blocks stale results.
date: 2026-12-18
status: current
---

# Re-evaluate only changed steps and dependents

## Purpose

The engineer changing or resetting an input on a settled graph uses this capability to re-run only the affected path next time; without it, every what-if repeats the whole graph or leaves stale results.

---

Once a named input changes or an active change is reset on a graph that has run, the next evaluation reruns that step and every step downstream, while settled upstream work stays settled and unrelated branches stay untouched. A change or reset during a run is allowed: the running attempt finishes with what it started with, and its result is not retroactively changed; the next evaluation applies the change to the affected path. A changed outer step replaces its returned inner graph instead of leaving a stale connection. After a cancelled attempt, a new input runs cleanly, and a stale result from an earlier evaluation cannot settle the new result. Selective re-evaluation applies to graph evaluation; a standalone run always executes fresh through (Run one step on its own) `CP-093`.

**The request** is "after I change or reset this input, rerun on the next evaluation only the step and the steps that depend on it, not the settled work before it."

**The goal** is a selective re-evaluation on the next evaluation of the changed step and its downstream dependents, with settled upstream reused, unrelated branches untouched, a running attempt finishing unchanged, and stale results unable to overwrite the new value.

**The observable outcome** is that a caller can change one input and have only its affected path rerun on the next evaluation, keeping settled upstream and unrelated branches, replacing the old result and any returned inner graph, and leaving a running attempt's outcome unchanged.

1. After a change or reset on an evaluated graph, the next evaluation runs only that step and its downstream dependents; settled upstream work is kept and does not run again.
2. Unrelated branches keep their results and do not run again.
3. A later read yields the new value; a stale result from an earlier evaluation cannot overwrite it.
4. A change or reset during a run is allowed: the running attempt finishes with what it started with, and the next evaluation applies the change to the affected path.
5. A changed outer step replaces its returned inner graph without a stale connection, and after a cancelled attempt a new input runs cleanly.

**Where it fits.** Changing the input that starts this re-evaluation is (Change or reset one input of a step) `CP-091`; clearing a step's run state instead of changing an input is (Reset a step's run state) `CP-101`; evaluating the graph is (Evaluate a dependency graph) `CP-066`; resolving returned work is (Resolve returned work to its final value) `CP-067`; reading the new value is (Wait for and inspect a step's own result) `CP-068`; seeing the refreshed shape and recorded returned connections is (Inspect a graph's shape and connections) `CP-088`.

**Where it strains.** Re-evaluation happens on the next evaluation: until then, a read may still see the previous settled result. Only steps connected to the changed step rerun; a changed step with no downstream reruns alone. Clearing a step's run state is a separate act through (Reset a step's run state) `CP-101`, not an input change. Every change reruns the affected path even when the new value equals the old one. A reset restores the baseline even when no change remains active. The previous result is replaced, not kept as history. Fixing a failed step and re-running only its path is not yet promised.
