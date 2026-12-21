---
id: CP-018
type: capability
title: Order dependent tasks
summary: A run orders dependent steps by declared dependencies in any shape; a failed dependency's dependents are recorded as skipped, and a cyclic dependency is refused rather than executed
date: 2026-10-14
status: current
---

# Order dependent tasks

## Purpose

The engineer modelling steps that depend on one another uses this capability to have the run execute
and record them in dependency order; without it, a dependent could start before its input exists and
a failed upstream would not record its skipped dependents.

---

A run needs a simulation result to feed an evaluation and an aggregate that waits on every evaluation, while a join waits on two independent upstreams. The dependency shape is whatever the work needs: fan-out, fan-in, diamonds, or one upstream shared by two dependents. The run orders those steps so a dependency finishes before its dependent starts and hands it its result, and records that order and any skips.

**The request** is "run these steps in whatever dependency shape they form, and record the order and skips."

**The goal** is dependency ordering for any shape reflected in the run and its record, with a dependent receiving its dependency's result, failed-dependency dependents recorded as skipped, and a cycle refused before work starts.

**The observable outcome** is that no step starts before every step it depends on has finished, and it receives each dependency's result as input. Fan-out, fan-in, diamonds, and a shared upstream are ordered within the run. A circular dependency is refused before the run executes any step rather than deadlocking. A failed dependency does not let its dependents start; they are recorded as skipped.

1. A step never starts before every step it depends on has finished, and it receives those results as inputs.
2. Fan-out, fan-in, diamonds, and one upstream shared by two dependents are ordered within the run.
3. A circular dependency is refused before the run executes any step rather than deadlocking.
4. A failed dependency blocks its dependents, which do not start and are recorded as skipped.
5. Ordering applies within one run; a cycle is refused rather than broken or reordered, and independent branches may run at the same time.

**Where it fits.** Independent steps running at the same time is (Run independent tasks concurrently) `CP-017`; a failed dependency's effect is recorded under (Audit a run) `CP-020`; graph composition and dependency-ordered evaluation are the futures package's (Compose and evaluate a dependency graph) capability, and cycle inspection is its (Inspect and validate a graph) capability.

**Where it strains.** A cycle is refused before any step runs rather than being broken or reordered; ordering constraints apply within one run.
