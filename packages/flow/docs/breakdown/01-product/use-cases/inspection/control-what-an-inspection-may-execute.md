---
id: CP-049
type: capability
title: Control what an inspection may execute
summary: The inspector can allow only steps declared safe, plus one chosen step on demand, to open during inspection while all other work stays closed
date: 2026-12-09
status: current
---

# Control what an inspection may execute

## Purpose

The inspector deciding which work an inspection may run uses this capability to allow only safe steps and one chosen step on demand; without it, inspection either stays shallow or runs expensive steps.

---

The inspector preparing an inspection chooses which work it may run: steps declared cheap and side-effect-free enough may open during inspection, and one chosen step may be opened on demand with whatever it depends on. Every other step stays closed.

**The request** is "let the inspection open this cheap step, or this one step, without opening everything."

**The goal** is to expose nested work without running expensive or side-effecting steps.

**The observable outcome** is that only steps the inspector declares safe open during inspection, one chosen step opens with its prerequisites, and all other work stays closed.

1. Only steps declared safe open during inspection.
2. One chosen step can be opened together with its prerequisites.
3. Steps neither declared safe nor chosen stay closed.
4. Opening an expensive step blocks the inspection until it finishes.
5. A wrongly declared step runs its side effects, because nothing verifies the declaration.

**Where it fits.** It applies to (Inspect a flow before a run) `CP-045`.

**Where it strains.** The declaration is trusted, so the inspector carries the side-effect risk; opening an expensive step spends its full duration inside the inspection.
