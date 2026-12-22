---
title: Future steps
summary: The capabilities a program calls to run and inspect one step on its own, observe it, and bound its attempts
---

# Future steps

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-089** [Observe a step's lifecycle](observe-a-steps-lifecycle.md) — Observe each started step execution's start and exactly one settlement without changing its body, with any failure observed before settlement and observer failure kept harmless.
- **CP-090** [Set retry and time limits on a step](set-retry-and-time-limits-on-a-step.md) — Declare a per-attempt time limit, retries, and delay for a step; stop isolated timed-out work, reject invalid declarations, and keep step outcomes deterministic.
- **CP-093** [Run and inspect one step on its own](run-one-step-on-its-own.md) — Run one step directly from available inputs, fresh on every call, inspect its own outcome with a bounded wait, and cancel only its current execution without touching other work.
<!-- pb:index:end -->
