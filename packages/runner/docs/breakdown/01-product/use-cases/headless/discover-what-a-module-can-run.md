---
id: CP-080
type: capability
title: Discover what a module can run
summary: An integrator can list a module's runnable flows and inspect their inputs before selecting one; nothing runs and no record is written
date: 2026-12-14
status: current
---

# Discover what a module can run

## Purpose

The integrator deciding what a module can run uses this capability to list its runnable flows and inspect each flow's inputs before selecting one; without it, every host rescans the module or guesses a flow name.

---

A host or pipeline needs to see what a module exposes before it selects a flow or builds a plan. It names the module and gets every runnable flow by name, with each flow still inspectable for the inputs it accepts; the shell can print the same flow names with each flow's first documentation line without needing a plan. Nothing runs and no record is written.

**The request** is "tell me what this module can run before anything runs."

**The goal** is to name a module once and learn its runnable flows and the inputs each flow accepts, so that selection and planning are not guesses.

**The observable outcome** is that every runnable flow in the module is reported by flow name, a module with no flows reports that none were found, a duplicate flow name is refused by naming the repeated flow name rather than choosing one, the shell lists flow names with their first documentation lines without a plan, and no flow runs and no run record is written.

1. Every runnable flow the module exposes is reported by its flow name.
2. A duplicate flow name in one module is refused with an error naming the repeated flow name instead of choosing one.
3. The shell lists a module's flows without a plan, showing each flow name and its first documentation line; a module with no flows reports that none were found.
4. Each reported flow remains inspectable for the inputs it accepts without executing it.
5. Discovery runs no flow and writes no run record.

**Where it fits.** It precedes (Run a flow from a host program) `CP-057` and (Produce a plan without running) `CP-081`; the plan shape that follows selection is the flow package's (See a flow before it runs) capability, and shell listing is part of (Start runs from a shell or pipeline) `CP-028`.

**Where it strains.** It reports only flows exposed as attributes of the module, so a flow not exposed there is invisible. A duplicate flow name is refused rather than resolved, and the shell listing stops at names and first documentation lines; a caller that needs input details inspects the discovered flow itself.
