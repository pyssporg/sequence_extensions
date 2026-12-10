---
id: CP-059
type: capability
title: Know how much of a flow is inspected
summary: Whether every step has a value or work still waits
date: 2026-12-10
status: current
---

# Know how much of a flow is inspected

## Purpose

The viewer deciding whether an inspection is complete enough to trust uses this capability to see whether any step still waits; without it, a partial inspection reads like a finished one.

---

An inspection may cover only part of a flow: some steps have values, others still wait on work that has not run. The viewer asks whether the inspection is whole. The answer distinguishes a flow where every step has a value from one where work still waits, and it names the waiting steps.

**The request** is "is this inspection complete, or is something still missing?"

**The goal** is to decide whether the inspection can be trusted before spending a run.

**The observable outcome** is that the viewer learns whether every step has a value; if not, the steps that still wait are named with the dependency they wait on, and no value is invented for them.

1. A complete inspection reports that every step has a value.
2. A partial inspection reports that work still waits.
3. Waiting steps are named with the dependency they wait on.
4. The answer changes as steps are opened or values arrive.
5. "Complete" means every step has a value, not that every value is final.

**The evidence** is that the public inspection path is not yet built, so no test yet proves the completeness answer.

**Where it fits.** It is read alongside (Inspect a flow before a run) `CP-045` and changes when (Control what an inspection may execute) `CP-049` opens a step.

**Where it strains.** A partial inspection is not an error; it says only that work waits. A step hidden inside an unopened expensive step cannot be counted.
