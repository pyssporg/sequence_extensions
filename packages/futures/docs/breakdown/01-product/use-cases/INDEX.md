---
title: Use cases
summary: The capabilities a program calls through the dependency-graph substrate
---

# Use cases

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-066** [Evaluate a dependency graph](evaluate-a-dependency-graph.md) — Run a requested dependency graph in dependency order, overlap independent branches, evaluate shared steps once per evaluation, and fail a cycle visibly
- **CP-067** [Chain a returned future](chain-a-returned-future.md) — A step may hand back another pending result inside or outside the graph, and the caller reads its value or failure through the step without tying up execution capacity
- **CP-068** [Bound and inspect a result](bound-and-inspect-a-result.md) — Wait for a step with a time bound, tell a ready value from failure, cancellation, and still-pending work, and read the outcome later without losing work or rerunning
- **CP-076** [Decide what a failure does](decide-what-a-failure-does.md) — A failing step's error reaches the caller unchanged and never as a value, its dependents cancel transitively, and independent work continues
- **CP-088** [Inspect a graph's shape and connections](inspect-a-graphs-shape.md) — See a built graph's steps, order, edges, and roots as readable text and plain data before anything runs, and see resolved inner graphs and returned edges after a step returns one
- **CP-089** [Observe a step's lifecycle](observe-a-steps-lifecycle.md) — Learn when each step starts, settles, and fails out of band, without wrapping or editing step bodies, and keep an observer failure from changing the run
- **CP-090** [Declare a step's attempt bound](declare-a-steps-attempt-bound.md) — Give a step a time limit per attempt, a retry count, and a delay, stop an isolated timed-out attempt, reject an invalid declaration, and report each attempt's outcome and duration
- **CP-091** [Override one input of a built step](override-one-input-of-a-built-step.md) — Change or reset one named input or default variable of a built step by parameter name, keeping its other arguments, rewiring its connections, and rejecting names the step does not accept
- **CP-092** [Re-evaluate only the changed step and its dependents](re-evaluate-only-the-changed-step-and-its-dependents.md) — After a named argument changes or an active override is reset on a graph already evaluated, re-run only that step and its dependents on the next evaluation, keep settled upstream work, and let a running attempt finish its start-time snapshot
<!-- pb:index:end -->
