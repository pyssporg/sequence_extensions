---
id: CP-018
type: capability
title: Order dependent tasks — general DAG
summary: Steps may depend on other steps in any shape, joins and diamonds included; a dependent step receives its dependency's result; cycles are rejected at declaration
date: 2026-10-14
status: current
---

# Order dependent tasks — general DAG

## Purpose

The engineer modelling work whose steps depend on one another uses this capability to order them as a
general graph; without it, a dependent step can start before its input exists and a cycle deadlocks
rather than being rejected.

---

Evaluate needs the simulation result and aggregate every evaluation, while a join needs two independent
upstreams; the shape is whatever work needs, and a dependency finishes before its dependent starts. The
request is any shape (fan-out, fan-in, diamonds); the goal is ordering and rejecting a cycle when
declared, not at deadlock.

1. A step never starts before every step it depends on has finished, and it receives its dependency's
   result as input; an unfinished step's result passed positionally or by name makes the dependent wait.
2. The dependency shape is whatever the work needs — fan-out, fan-in, diamonds, and one upstream shared
   by two dependents.
3. A circular dependency is rejected when declared, not at deadlock; a failed dependency does not let
   its dependents start, and a cycle is rejected rather than broken.

**Evidence.** `packages/flow/tests/test_node.py:151` has
`test_node_can_return_plain_future_and_future_argument_becomes_dependency`;
`packages/flow/tests/test_run.py:253` has `test_dependencies_instances_and_skips_keep_identity`;
`packages/futures/tests/test_graph_future.py:140` has `test_diamond_graph_shared_dependency` and `:319`
has `test_bind_raises_on_cycle` — edge semantics, diamonds, and cycle detection.

Independent steps running at the same time is (Run independent tasks concurrently) `CP-017`; a failed
dependency's effect on dependents is (Audit a run) `CP-020`. A cycle is rejected; the engine does not
try to break or reorder one.
