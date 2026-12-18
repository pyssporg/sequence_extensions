---
id: CP-092
type: capability
title: Re-evaluate only changed steps and dependents
summary: After an input change or reset, the next evaluation reruns only the changed step and its dependents, keeping other work and preventing stale results from overwriting.
date: 2026-12-18
status: current
---

# Re-evaluate only changed steps and dependents

## Purpose

The engineer changing or resetting an input on an evaluated graph uses this capability to re-run only the affected path next time; without it, every what-if repeats the whole graph or leaves stale results.

---

Once a named input changes or is reset on a graph that has run, the changed step's stored outcome and failure origin are invalidated, and the next evaluation reruns that step and its downstream dependents, keeping settled upstream and unrelated branches. A read of the changed step before that evaluation reports no current result. A change or reset during a run leaves the running attempt with the inputs it started with and applies on the next evaluation.

**The request** is "after I change or reset this input, rerun on the next evaluation only the step and the steps that depend on it, not the settled work before it."

**The goal** is selective re-evaluation next time of the changed step and its downstream dependents, with settled upstream reused, unrelated branches untouched, the changed step's stored outcome cleared until then, a running attempt unchanged, and stale results unable to overwrite the new value.

**The observable outcome** is that a caller can change one input and see the changed step's stored outcome cleared until the next evaluation, have only its affected path rerun then, keep settled upstream and unrelated branches, and rely on a running attempt staying unchanged while stale results cannot overwrite the new value.

1. After a change or reset on an evaluated graph, the next evaluation runs only that step and its downstream dependents; settled upstream does not run again.
2. Unrelated branches keep their results and do not run again.
3. Before the next evaluation a read of the changed step reports no current result; after it, a later read yields the new value, and a stale result from an earlier evaluation cannot overwrite it.
4. A change or reset during a run leaves the running attempt with the inputs it started with and applies on the next evaluation.
5. A changed step that returned another graph replaces it without leaving a stale connection.

**Where it fits.** Overwriting the input is (Overwrite one input of a step) `CP-091`; clearing run state instead is (Reset a step's run state) `CP-101`; forcing the whole chain is (Force a re-run of the full chain) `CP-104`; evaluating the graph is (Evaluate a dependency graph) `CP-066`; seeing the refreshed shape is (Inspect a graph's shape and connections) `CP-088`.

**Where it strains.** Re-evaluation happens on the next evaluation; until then the changed step has no current result to read. Only steps downstream of the changed step rerun; a step with no downstream reruns alone. Clearing run state is separate through (Reset a step's run state) `CP-101`, not an input change, and the previous result is invalidated, not kept as history. To rerun every reachable step even when nothing changed, force (Force a re-run of the full chain) `CP-104`.
