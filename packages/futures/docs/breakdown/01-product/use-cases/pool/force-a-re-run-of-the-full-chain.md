---
id: CP-104
type: capability
title: Force a re-run of the full chain
summary: Force the next evaluation to run every reachable step again without changing inputs or graph, discarding cached work and preventing stale results from overwriting.
date: 2026-12-18
status: current
---

# Force a re-run of the full chain

## Purpose

The engineer wanting a clean run of an evaluated chain uses this capability to force every reachable step to execute again without changing inputs or rebuilding the graph; without it, a clean re-run means clearing steps one by one or constructing a new graph.

---

A graph that has run reuses settled work by default. A caller may still want a fresh execution of the whole chain without editing an input or clearing each step. Forcing reruns every step reachable from the starting step in dependency order, once per shared step, keeping inputs, limits, observations, and relationships unchanged.

**The request** is "rerun this whole chain now, even though nothing changed."

**The goal** is a fresh evaluation of every step reachable from the starting step, in dependency order within the bound, with the graph and inputs untouched.

**The observable outcome** is that a caller can force a full chain rerun, have every reachable step execute again and fresh values replace earlier ones, while inputs, limits, observations, and graph relationships stay unchanged and stale results cannot overwrite the new run.

1. Every step reachable from the starting step executes again in dependency order within the bound; a shared step runs once and gives each dependent its fresh result.
2. Settled work in the chain is not reused even when inputs are unchanged.
3. Inputs, overrides, attempt limits, observations, and graph relationships stay unchanged; forcing does not rebuild the graph or reset steps individually.
4. Normal evaluation semantics still apply: returned work resolves recursively, failures and cancellation behave as usual through (Cancel only work that depends on a failure) `CP-076` and (Cancel an evaluation and its pending work) `CP-097`, and cycles fail visibly.
5. A force requested while an evaluation is already running applies on the next evaluation and leaves that run on its starting state; stale results from an earlier run cannot overwrite the forced run, and later evaluations reuse the fresh results unless changed or forced again.

**Where it fits.** Evaluating the graph is (Evaluate a dependency graph) `CP-066`; rerunning only changed steps is (Re-evaluate only changed steps and dependents) `CP-092`; clearing one step's run state is (Reset a step's run state) `CP-101`; overwriting an input is (Overwrite one input of a step) `CP-091`; running one step fresh is (Run one step on its own) `CP-093`.

**Where it strains.** Forcing reruns the chain reachable from the starting step, not unrelated branches, and changes no inputs, limits, observations, or relationships. It is a one-time evaluation choice, not a standing mode; clearing a single step remains (Reset a step's run state) `CP-101`.
