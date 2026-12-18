---
id: CP-018
type: capability
title: Order dependent tasks
summary: Steps may depend on other steps in any shape, joins and diamonds included; dependencies finish first, shared upstreams run once, cycles are rejected when declared, and a failed dependency blocks its dependents
date: 2026-10-14
status: current
---

# Order dependent tasks

## Purpose

The engineer modelling work whose steps depend on one another uses this capability to order them as a
general graph; without it, a dependent step can start before its input exists and a cycle deadlocks
rather than being rejected.

---

Evaluate needs the simulation result and aggregate every evaluation, while a join needs two independent upstreams. The dependency shape is whatever the work needs: fan-out, fan-in, diamonds, or one upstream shared by two dependents. A dependency finishes before its dependent starts and hands it its result.

**The request** is "run these steps in whatever dependency shape they form, and refuse a cycle before any work starts."

**The goal** is dependency ordering for any shape, with a dependent receiving its dependency's result and a cycle rejected when declared rather than at deadlock.

**The observable outcome** is that no step starts before every step it depends on has finished, and it receives each dependency's result as input. Fan-out, fan-in, diamonds, and a shared upstream all work, and a shared upstream executes once. A circular dependency is rejected when declared before any step runs. A failed dependency does not let its dependents start; they are recorded as skipped.

1. A step never starts before every step it depends on has finished, and it receives those results as inputs.
2. Fan-out, fan-in, diamonds, and one upstream shared by two dependents all work, and the shared upstream runs once.
3. A circular dependency is rejected when declared, before any step executes, rather than deadlocking during the run.
4. A failed dependency blocks its dependents, which do not start and are recorded as skipped.
5. Ordering applies within one run; a cycle is refused rather than broken or reordered, and independent branches may run at the same time.

**Where it fits.** Independent steps running at the same time is (Run independent tasks concurrently) `CP-017`; a failed dependency's effect is recorded under (Audit a run) `CP-020`.

**Where it strains.** A cycle is rejected rather than broken or reordered; ordering constraints apply within one run.
