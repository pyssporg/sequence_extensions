---
title: Core inspection
summary: The library capability for inspecting and resolving a flow before a run
---

# Core inspection

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-045** [Inspect a flow before a run](inspect-a-flow-before-a-run.md) — Structure, nested work, cheap values, and what still waits before a run
- **CP-049** [Control what an inspection may execute](control-what-an-inspection-may-execute.md) — Declared cheap steps open during inspection; one chosen step opens on demand
- **CP-051** [Re-inspect a flow with new parameters](re-inspect-a-flow-with-new-parameters.md) — Work created by a parameter and cheap values update before the expensive run
- **CP-055** [Save and load an inspection plan](save-and-load-an-inspection-plan.md) — Persist the opened scope, inputs, and step settings; restore them later
- **CP-058** [See what depends on a step](see-what-depends-on-a-step.md) — Which later steps wait on a value, before a change
- **CP-059** [Know how much of a flow is inspected](know-how-much-of-a-flow-is-inspected.md) — Whether every step has a value or work still waits
- **CP-060** [Discard work an input change invalidates](discard-work-an-input-change-invalidates.md) — A changed input clears results computed from its old value
- **CP-061** [Read a step's records from the flow](read-a-step-s-records-from-the-flow.md) — A held flow gives one step's records without reopening the log
<!-- pb:index:end -->
