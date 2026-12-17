---
id: CP-091
type: capability
title: Override one input of a built step
summary: Change one named input of a built step by its parameter name, keeping its other inputs, rewiring its connections, and rejecting names the step does not accept
date: 2026-12-17
status: current
---

# Override one input of a built step

## Purpose

The engineer holding a built graph uses this capability to change one named input of one step without rebuilding the graph or replacing its other inputs; without it, every parameter variation rebuilds the graph or overwrites the whole argument set.

---

A graph may be built before all inputs are known, or for a what-if pass or parameter sweep over the same structure. The caller supplies a value under a parameter name the step accepts: that one input changes while the step's other inputs stay as they were, and a changed connection rewires the step's edges. A name the step does not accept, or a name reserved for attempt options, is rejected and leaves the inputs unchanged. The change targets one step occurrence only — a sibling step or shared upstream step keeps its own inputs. A change before an evaluation takes effect on the next evaluation; a change after a run raises the related need to re-run only the affected path, described in (Re-evaluate only the changed step and its dependents) `CP-092`.

**The request** is "change this one input of this step by name, keeping its other inputs."

**The goal** is a named merge into the step's inputs by parameter name, with connections recomputed and the step's other inputs preserved, before or after a run, and invalid names refused with inputs unchanged.

**The observable outcome** is that a named change replaces the matching input and leaves the other inputs as they were; a parameter passed positionally can be changed by name; a changed input that is a step dependency rewires the connections; an unaccepted or reserved name is rejected with inputs unchanged; and other steps, including sharing upstream steps, keep their own inputs.

1. A named change replaces the matching input, whether it was originally passed positionally or by name, and leaves the step's other inputs unchanged.
2. A changed input that is a step dependency recomputes the connections; before a run, the new dependency is honoured and the old one dropped.
3. A name the step does not accept is rejected with the step's inputs unchanged; a reserved option name is rejected too.
4. A change targets one step occurrence only; sibling steps and shared upstream steps keep their own inputs.
5. A change applies before an evaluation or after one; re-evaluating after a change is (Re-evaluate only the changed step and its dependents) `CP-092`.

**Where it fits.** Building the graph being changed is (Evaluate a dependency graph) `CP-066`; a step returning a nested graph is (Chain a returned future) `CP-067`; reading the new value is (Bound and inspect a result) `CP-068`; seeing the refreshed graph is (Inspect a graph's shape and connections) `CP-088`; re-running after the change is (Re-evaluate only the changed step and its dependents) `CP-092`.

**Where it strains.** A change is per named parameter, not wholesale replacement; the legacy whole-set replacement and reset remain a separate pre-run surface described in the package reference and are not this promise. Inputs hold objects by reference, and the caller owns what those objects contain. There is no post-run reset to construction inputs; the caller changes back with another override. Swapping a dependency after a run follows the same path but is not yet promised.
