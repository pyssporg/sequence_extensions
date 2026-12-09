---
id: CP-018
type: capability
title: Order dependent tasks — general DAG
summary: Nodes may depend on other nodes in any shape, joins and diamonds included; a dependent node receives its dependency's result; cycles are rejected at declaration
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

**The goal** is to have a dependent finish before its dependent starts and to
reject a circular dependency when it is declared, not at deadlock.

**The observable outcome** is that a dependent node never starts before its
dependency finishes, receives its dependency's result as its input, and a
circular dependency is rejected when declared.

**The evidence** is
`tests/flow/test_node.py::test_submit_future_argument_becomes_dependency`;
`tests/flow/test_node.py::test_submit_future_as_keyword_argument`;
`tests/graph/test_graph_future.py` — substrate edge semantics and cycle
detection.

**Where it fits.** Independent nodes running at the same time is
(Run independent tasks concurrently) `CP-017`; a failed dependency's
effect on dependents is (Audit a run) `CP-020`.

**Where it strains.** How the need is met belongs to
(Shipped surface) `INFO-002` and (Engine design) `INFO-011`.
