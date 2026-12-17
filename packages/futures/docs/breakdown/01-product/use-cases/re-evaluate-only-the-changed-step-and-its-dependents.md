---
id: CP-092
type: capability
title: Re-evaluate only the changed step and its dependents
summary: After a named input changes on a graph already in an evaluation, re-run only that step and its downstream dependents, keep settled upstream work, and refuse an in-flight change
date: 2026-12-17
status: current
---

# Re-evaluate only the changed step and its dependents

## Purpose

The engineer changing an input on a graph that has already run uses this capability to re-run only the affected path and keep settled upstream work; without it, every what-if repeats the whole graph or leaves stale results in place.

---

Once a step's input changes on a graph that has already run, the caller expects that step and every step downstream of it to run again, while settled upstream work stays settled and unrelated branches stay untouched. The caller asks for the affected result again and receives the new value; the previous result is replaced. If any affected step has started and not settled, the change is refused before any input or result is touched, keeping the run coherent. Returned work is part of the path: a changed outer step replaces its returned inner graph instead of leaving a stale edge. After a cancelled attempt, a changed input runs cleanly, and stale completions cannot settle the new result.

**The request** is "after changing this input, re-run only the step and the steps that depend on it, not the settled work before it."

**The goal** is a selective re-evaluation of the changed step and its transitive downstream dependents in the same evaluation, with settled upstream reused, unrelated branches untouched, in-flight changes refused before mutation, and stale results unable to overwrite the new value.

**The observable outcome** is that after an input change on a run graph only the changed step and its downstream dependents run again while settled upstream work stays settled; unrelated branches keep their results and do not run again; a later result read yields the new value; a stale result from the earlier evaluation cannot overwrite it; an affected step that has started and not settled causes the change to be refused before mutation; a changed outer step replaces its returned inner graph; and after a cancelled attempt a new input runs cleanly.

1. After a change to a step on a run graph, only that step and its downstream dependents run again; settled upstream work is kept and does not run a second time.
2. Unrelated branches keep their results and do not run again.
3. A later result read yields the new value; a stale result from the earlier evaluation cannot overwrite it.
4. If the changed step or any affected downstream step has started and not settled, the change is refused before its inputs or results are modified, and the existing run stays intact.
5. A changed outer step that returns an inner graph replaces the old inner graph without a stale edge, and after a cancelled attempt a new input runs cleanly.

**Where it fits.** Changing the input that starts this re-evaluation is (Override one input of a built step) `CP-091`; evaluating the graph is (Evaluate a dependency graph) `CP-066`; a changed outer step returning work is (Chain a returned future) `CP-067`; reading the new value is (Bound and inspect a result) `CP-068`; seeing the refreshed shape is (Inspect a graph's shape and connections) `CP-088`.

**Where it strains.** Re-evaluation stays within the evaluation that owns the graph: only steps connected to the changed step rerun, and a graph already in another evaluation cannot be changed. A changed step with no downstream reruns alone. Every override counts as a change and reruns the affected path even when the supplied value equals the old one. The previous result is replaced rather than kept as history. Fixing a failed step and re-running only its path follows the same mechanism but is not yet promised.
