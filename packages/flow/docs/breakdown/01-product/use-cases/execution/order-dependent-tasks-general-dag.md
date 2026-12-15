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

The engineer modelling work whose steps depend on one another uses this
capability to order them as a general graph; without it, a dependent step can
start before its input exists and a cycle deadlocks rather than being rejected.

---

Evaluate needs the simulation result and aggregate needs every evaluation, while
a join needs two independent upstreams; the dependency shape is whatever the
work needs, and a dependency finishes before its dependent starts.

**The request** is "let the dependency shape be whatever the work needs:
fan-out, fan-in, diamonds."

**The goal** is to have a dependency finish before its dependent starts and to
reject a circular dependency when it is declared, not at deadlock.

**The observable outcome** is that a dependent step never starts before its
dependency finishes, receives its dependency's result as its input, and a
circular dependency is rejected when declared.

1. A step never starts before every step it depends on has finished, and it
   receives its dependency's result as input.
2. The dependency shape is whatever the work needs — fan-out, fan-in, diamonds,
   and one upstream shared by two dependents.
3. A circular dependency is rejected when declared, not at deadlock.
4. An unfinished step's result passed as an argument, positionally or by name,
   makes the dependent wait for it.
5. A failed dependency does not let its dependents start; a cycle is rejected
   rather than broken.

**The evidence** is
`packages/flow/tests/test_node.py::test_node_can_return_plain_future_and_future_argument_becomes_dependency`
(line 151); `packages/flow/tests/test_run.py::test_dependencies_instances_and_skips_keep_identity`
(line 253); and `packages/futures/tests/test_graph_future.py::test_diamond_graph_shared_dependency`
(line 140) and `test_bind_raises_on_cycle` (line 319) — edge semantics, diamonds,
and cycle detection.

**Where it fits.** Independent steps running at the same time is
(Run independent tasks concurrently) `CP-017`; a failed dependency's
effect on dependents is (Audit a run) `CP-020`.

**Where it strains.** A cycle is rejected; the engine does not try to break or
reorder one.
