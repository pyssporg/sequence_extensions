---
id: CP-092
type: capability
title: Re-evaluate only changed steps and dependents
summary: After an input change or reset, the next evaluation reruns only that step and its dependents, keeping other work and blocking stale results.
date: 2026-12-18
status: current
---

# Re-evaluate only changed steps and dependents

## Purpose

The engineer changing or resetting an input on a settled graph uses this capability to re-run only the affected path next time; without it, every what-if repeats the whole graph or leaves stale results.

---

Once a named input changes or an active change is reset on a graph that has run, the next evaluation reruns that step and its downstream dependents, keeping settled upstream and unrelated branches. A change or reset during a run leaves the running attempt with what it started with and applies on the next evaluation. A changed outer step replaces its returned inner graph, a stale earlier result cannot settle the new one, and a standalone run always executes fresh through (Run one step on its own) `CP-093`.

**The request** is "after I change or reset this input, rerun on the next evaluation only the step and the steps that depend on it, not the settled work before it."

**The goal** is selective re-evaluation next time of the changed step and its downstream dependents, with settled upstream reused, unrelated branches untouched, a running attempt unchanged, and stale results unable to overwrite the new value.

**The observable outcome** is that a caller can change one input and have only its affected path rerun next, keeping settled upstream and unrelated branches, replacing the old result and any returned inner graph, and leaving a running attempt unchanged.

1. After a change or reset on an evaluated graph, the next evaluation runs only that step and its downstream dependents; settled upstream does not run again.
2. Unrelated branches keep their results and do not run again.
3. A later read yields the new value; a stale result from an earlier evaluation cannot overwrite it.
4. A change or reset during a run is allowed: the running attempt keeps what it started with, and the next evaluation applies the change.
5. A changed outer step replaces its returned inner graph without a stale connection, and after a cancelled attempt a new input runs cleanly.

**Where it fits.** Changing the input is (Change or reset one input of a step) `CP-091`; clearing run state instead is (Reset a step's run state) `CP-101`; evaluating the graph is (Evaluate a dependency graph) `CP-066`; seeing the refreshed shape is (Inspect a graph's shape and connections) `CP-088`.

**Where it strains.** Re-evaluation happens on the next evaluation; until then a read may see the previous result. Only steps connected to the changed step rerun; one with no downstream reruns alone. Clearing run state is separate through (Reset a step's run state) `CP-101`, not an input change. Any change reruns the affected path even when the value is unchanged, and a reset restores the baseline even with no active change. The previous result is replaced, not kept as history. Fixing a failed step and re-running only its path is not yet promised.
