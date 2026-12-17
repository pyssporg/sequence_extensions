---
id: CP-091
type: capability
title: Override one input of a built step
summary: Change or reset one named input or default variable of a built step by parameter name, keeping its other arguments, rewiring its connections, and rejecting names the step does not accept
date: 2026-12-17
status: current
---

# Override one input of a built step

## Purpose

The engineer holding a built graph uses this capability to change or reset one named input of one step without rebuilding the graph or replacing its other inputs; without it, every parameter variation rebuilds the graph or overwrites the whole argument set.

---

An input is an argument explicitly supplied when building a step; a default variable is a parameter with a default not supplied at construction, so its default applies unless overridden. Both can be overridden by parameter name with a value, an object held by reference, or a future treated as a dependency and resolved before the call; other arguments stay unchanged, and a changed connection rewires its edges. An unaccepted or reserved option name is rejected with arguments unchanged, and the change targets one step occurrence only. An override is not one-shot: while active it applies on every execution and evaluation until replaced or another override changes it. A reset removes one named override: an explicit input returns to its construction baseline, a default variable to its function default, and a future override is detached from its dependency edge with the baseline restored. It only changes stored arguments and the step's change revision; no pool or binding step is involved. A change or reset during a running workflow is allowed: the running attempt finishes on its start-time state, and the next evaluation applies the change through (Re-evaluate only the changed step and its dependents) `CP-092`: the target and dependents rerun, settled upstream stays untouched, and a reset counts as a change like an override.

**The request** is "change or reset this one named argument of this step by name, keeping its other arguments."

**The goal** is a named override of an input or default variable by parameter name, active until replaced or reset, and a reset restoring one named baseline before, during, or after a run, refusing invalid names unchanged.

**The observable outcome** is a replaced input or default variable with other arguments intact, rewired connections, a persistent override, a restored baseline on reset, refused invalid names, a running attempt left on its start-time state, and siblings keeping their own arguments.

1. A named override replaces the matching input or default variable, leaving other arguments unchanged; it may be a value, object held by reference, or future dependency.
2. A changed dependency recomputes connections; the new dependency is honoured and the old one dropped, before, during, or after a run.
3. An active override applies on every execution and evaluation until replaced or another override changes it.
4. A reset removes one named override: an explicit input returns to its construction baseline, a default variable to its function default, and a future override is detached from its dependency edge with the baseline restored.
5. An override or reset only changes stored arguments and revision; no evaluation, pool, or bind step is needed, a change during a running workflow is allowed, and the next evaluation applies the new state.
6. An unaccepted or reserved name is rejected unchanged; a change or reset targets one occurrence only; sibling and shared upstream steps keep their own arguments; a reset counts as a change like an override.

**Where it fits.** Building the graph is (Evaluate a dependency graph) `CP-066`; returned work is (Chain a returned future) `CP-067`; reading is (Bound and inspect a result) `CP-068`; shape is (Inspect a graph's shape and connections) `CP-088`; re-evaluation is (Re-evaluate only the changed step and its dependents) `CP-092`.

**Where it strains.** A change or reset is per named parameter, not wholesale replacement; legacy wholesale replacement and restore remain a separate legacy surface in the package reference. A positional-only default with no existing positional slot cannot be addressed by name. Object contents stay caller-owned: mutations are visible and the library does not copy them. Swapping a dependency or resetting during a run follows the same lazy next-evaluation path.
