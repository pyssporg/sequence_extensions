---
id: CP-051
type: capability
title: Re-inspect a flow with new parameters
summary: Work created by a parameter and cheap values update before the expensive run
date: 2026-12-09
status: current
---

# Re-inspect a flow with new parameters

## Purpose

The program author choosing a configuration uses this capability to see a parameter's effect on the flow first; without it, the choice is made without seeing the work it creates.

---

A caller changes a settable parameter and inspects again; the work the parameter creates and the cheap values reflect the new parameter the same way every time before the expensive run.

**The request** is "what does this parameter do to the flow?"

**The goal** is to choose a configuration, or restore a parameter to its declared value, before committing to the run.

**The observable outcome** is that the inspection reflects the new parameter, restoring it returns the declared value, and results computed from the old value do not survive.

1. After changing a parameter, no result computed from the old value is shown as current, and the nested work the parameter controls reflects the new value.
2. The same code and parameter always produce the same inspection.
3. Restoring the parameter shows the declared value again and leaves results that did not depend on it untouched.
4. A step whose input came from the old value waits for the new value instead of reusing a stale result.
5. A parameter that only reaches an unopened step cannot be observed before that step opens.

**The evidence** is `packages/flow/tests/test_plan_document.py::test_override_propagated_parameter_and_reset_overrides` (a parameter change creates the new nested work and `reset_overrides` restores the declared width), `test_override_targets_identity_and_rejects_bare_name` and `test_override_names_parameter_read_only_refused` (one identity changes and read-only code values stay fixed), and `packages/flow/tests/test_run.py::test_run_clears_provisional_values_and_recomputes` (recomputed values replace provisional inspection values).

**Where it fits.** It extends (Inspect a flow before a run) `CP-045` and uses (Control what an inspection may execute) `CP-049`.

**Where it strains.** An unopened step hides any parameter that only affects its inner work.
