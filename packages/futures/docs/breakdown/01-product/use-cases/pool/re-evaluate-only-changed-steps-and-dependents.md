---
id: CP-092
type: capability
title: Control re-evaluation of a graph
summary: Overwrite or reset one input, clear one step's run state, or force a rerun without changing the graph; the next evaluation reruns only affected work and stale results cannot overwrite.
date: 2026-12-18
status: current
---

# Control re-evaluation of a graph

## Purpose

The engineer holding a built or evaluated graph uses this capability to change one input, clear one step's state, or force a fresh chain and see only affected work rerun; without it, every variation rebuilds the graph or leaves stale results.

---

A built graph may need one named input overwritten without rebuilding it, one step's stored state cleared, or its reachable chain rerun while nothing changed. An overwrite targets one occurrence: other inputs and connections stay unchanged, resetting returns the input to its construction baseline and baseline dependency, an unknown name is refused, siblings and shared upstream are untouched, a running attempt keeps the inputs it started with, and object contents stay caller-owned. Clearing one step removes its stored outcome and failure origin without stopping running work or releasing capacity, blocks late settlement, and leaves its inputs, limits, observations, and relationships unchanged. Forcing reruns every reachable step once through shared nodes without changing inputs or graph, leaving unrelated branches untouched. After an input change or reset the next evaluation reruns only that step and its downstream dependents, with settled upstream and unrelated branches kept, and a read before then reports no current result.

**The request** is "change one input or step state, or rerun this chain, and have the next evaluation redo only what is affected."

**The goal** is one controlled change — overwrite, reset, clear, or force — that leaves the rest of the graph intact, reruns only affected work, and prevents stale results from overwriting fresh ones.

**The observable outcome** is that a caller can overwrite or reset one occurrence's input, clear one step's run state, or force a full chain rerun, see only affected work rerun on the next evaluation, keep other work and relationships intact, and rely on stale results unable to overwrite fresh values.

1. Overwriting one named input of one occurrence, or resetting it to its construction baseline and baseline dependency, leaves other inputs, connections, siblings, and shared upstream unchanged; an unknown name is refused, and object contents stay caller-owned.
2. Clearing one step's stored run state removes its stored outcome and failure origin, leaves inputs, limits, observations, and relationships unchanged, cannot stop running work or release capacity, blocks late settlement, and makes a later evaluation treat the step as unrun.
3. Forcing reruns every step reachable from the starting step once through shared nodes without changing inputs or graph, leaves unrelated branches untouched, and lets later evaluations reuse the fresh results.
4. After an input change or reset, the next evaluation runs only that step and its downstream dependents while unrelated branches keep their results; before it a read reports no current result, and a stale result cannot overwrite the new value.
5. An input change or reset during a run leaves the running attempt on its start inputs and applies on the next run or evaluation; a changed step that returned another graph replaces it without leaving a stale connection.

**Where it fits.** Composing and evaluating the graph is (Compose and evaluate a dependency graph) `CP-066`; inspecting its shape is (Inspect and validate a graph) `CP-088`; running one step fresh is (Run and inspect one step on its own) `CP-093`; cancelling an evaluation is (Cancel an evaluation and its pending work) `CP-097`; tracing a failure's cause is (Find the origin of a failure) `CP-105`.

**Where it strains.** Re-evaluation happens on the next evaluation; until then a changed or cleared step has no current result to read, and the previous result is invalidated rather than kept as history. Only steps affected by the change rerun; forcing reruns the chain reachable from its starting step, not unrelated branches, changes no inputs, limits, observations, or relationships, and is a one-time choice rather than a standing mode. Clearing is local and never stops running work or releases capacity.
