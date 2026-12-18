---
title: Use cases
summary: The capabilities a program calls through the dependency-graph substrate
---

# Use cases

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-066** [Evaluate a dependency graph](evaluate-a-dependency-graph.md) — Run a requested dependency graph in dependency order, overlap independent branches, run a shared step once per evaluation, and fail a cycle visibly
- **CP-067** [Forward a pending result from a step](chain-a-returned-future.md) — A step can hand back another pending result and the caller reads its value or failure through the outer step, whether that work belongs to the same graph or lives outside it, without tying up execution capacity
- **CP-068** [Bound and inspect a result](bound-and-inspect-a-result.md) — Wait for a step with a time bound, tell a ready value from failure, cancellation, and still-pending work, and read the outcome later without losing work or rerunning
- **CP-076** [Decide what a failure does](decide-what-a-failure-does.md) — A failing step's error reaches the caller unchanged and never as a value, its dependents are cancelled transitively, and independent work continues
- **CP-088** [Inspect a graph's shape and connections](inspect-a-graphs-shape.md) — See a built graph's steps, order, connections, and roots as readable text and structured data before anything runs, and see resolved inner work and its connection after a step hands one back
- **CP-089** [Observe a step's lifecycle](observe-a-steps-lifecycle.md) — Learn when each step starts, settles, and fails out of band, without wrapping or editing step bodies, and keep an observer failure from changing the run
- **CP-090** [Set retry and time limits on a step](declare-a-steps-attempt-bound.md) — An engineer can give a step a time limit per attempt, retries, and a delay; a timed-out isolated attempt is stopped, an invalid declaration is rejected before work, and each attempt's outcome and duration is reported
- **CP-091** [Change or reset one input of a built step](override-one-input-of-a-built-step.md) — Change or reset one named input of a built step by name, keeping its other inputs and connections, refusing names the step does not accept, and targeting one occurrence
- **CP-092** [Re-evaluate only the changed step and its dependents](re-evaluate-only-the-changed-step-and-its-dependents.md) — After an input changes or an active change is reset on an evaluated graph, the next evaluation reruns only that step and its dependents, keeps settled upstream and unrelated branches, and lets a running attempt finish unchanged
<!-- pb:index:end -->
