---
id: CP-049
type: capability
title: Control what an inspection may execute
summary: Declared cheap steps open during inspection; one chosen step opens on demand
date: 2026-12-09
status: current
---

# Control what an inspection may execute

## Purpose

The author or viewer deciding the cost and side effects of an inspection uses this capability to bound what may run; without it, inspection either stays shallow or runs expensive steps.

---

The author declares which steps are cheap and side-effect-free enough to open during inspection, and the viewer can open one chosen step on demand; every other step stays unopened.

**The request** is "let the inspection open this cheap step, or this one step, without opening everything."

**The goal** is to expose nested work without running expensive or side-effecting steps.

**The observable outcome** is that declared cheap steps run during inspection, a chosen step runs on demand with whatever it depends on, and all other steps stay unopened.

1. Only declared steps open during inspection.
2. The viewer can open one chosen step together with its prerequisites.
3. Steps neither declared nor chosen stay unopened.
4. Opening an expensive step blocks the inspection until it finishes.
5. A wrongly declared step runs its side effects, because nothing verifies the declaration.

**The evidence** is `packages/flow/tests/test_plan_document.py::test_auto_resolve_export_plan_and_load` (declared `auto_resolve` nodes open during `resolve`), `test_enable_auto_resolve_marks_only_one_node` (one chosen occurrence opens while the other stays unopened), and `test_override_propagated_parameter_and_reset_overrides` (resolving one node opens its prerequisite closure, then a wider `resolve` opens more).

**Where it fits.** It applies to (Inspect a flow before a run) `CP-045`.

**Where it strains.** The declaration is trust, so the author carries the side-effect risk; opening an expensive step spends its full duration inside the inspection.
