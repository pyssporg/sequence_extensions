---
title: Future steps
summary: The capabilities a program calls to build, run, observe, and bound one step on its own
---

# Future steps

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-068** [Wait for and inspect a step's own result](wait-for-and-inspect-a-steps-own-result.md) — Wait a bounded time for one step, distinguish its outcome from running, failure, or cancellation, and cancel that step.
- **CP-089** [Observe a step's lifecycle](observe-a-steps-lifecycle.md) — Observe each executed step's start, settlement, and failure without changing its body, and keep observer failure harmless.
- **CP-090** [Set retry and time limits on a step](set-retry-and-time-limits-on-a-step.md) — Declare a per-attempt time limit, retries, and delay for a step; stop isolated timed-out work, reject invalid declarations, and keep the verdict deterministic.
- **CP-091** [Overwrite one input of a step](overwrite-one-input-of-a-step.md) — Overwrite one named input of one step occurrence without disturbing siblings; resetting clears the overwrite and restores the baseline, with the next evaluation using the new input.
- **CP-093** [Run one step on its own](run-one-step-on-its-own.md) — Run one step directly from available inputs, fresh on every call, returning its exact result without evaluating its graph.
- **CP-094** [Pass a future as an input to a step](pass-a-future-as-an-input-to-a-step.md) — Pass another step's future as an input so the step depends on its result; a shared future stays one node, external pending inputs stay value-only, and nothing runs.
- **CP-101** [Reset a step's run state](reset-a-step-s-run-state.md) — Clear one step's stored run state back to before-run while keeping inputs, limits, observations, and relationships unchanged.
<!-- pb:index:end -->
