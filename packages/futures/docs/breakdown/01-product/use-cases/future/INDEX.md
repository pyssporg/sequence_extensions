---
title: Future steps
summary: The capabilities a program calls to build, run, observe, and bound one step on its own
---

# Future steps

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-068** [Wait for and inspect a step's own result](wait-for-and-inspect-a-steps-own-result.md) — Bound and inspect one step's own result, distinguish failure, cancellation, and running work, reuse it without rerunning, and cancel it.
- **CP-089** [Observe a step's lifecycle](observe-a-steps-lifecycle.md) — Observe each step execution's start, settlement, and failure without editing bodies, and keep observer failure harmless.
- **CP-090** [Set retry and time limits on a step](set-retry-and-time-limits-on-a-step.md) — Bound each attempt with a time limit, retries, and delay, report attempt outcomes and durations, stop isolated timeouts, and reject invalid declarations.
- **CP-091** [Change or reset one input of a step](change-or-reset-one-input-of-a-step.md) — Change or reset one named input of one step occurrence, keeping its other inputs and connections and restoring its baseline.
- **CP-093** [Run one step on its own](run-one-step-on-its-own.md) — Run one step directly from available inputs, executing it fresh on every call without evaluating its graph.
- **CP-095** [Return exactly what the step produced](return-exactly-what-the-step-produced.md) — A step's own result is exactly what its body returned, including a pending result, with no implicit resolution or waiting.
- **CP-101** [Reset a step's run state](reset-a-step-s-run-state.md) — Reset one step's run state to its initial before-run state, clearing its result, error, or cancellation while keeping its inputs, limits, and observations.
<!-- pb:index:end -->
