---
id: CP-093
type: capability
title: Run and inspect one step on its own
summary: Run one step directly from available inputs, fresh on every call, inspect its own outcome with a bounded wait, and cancel only its current execution without touching other work.
date: 2026-12-18
status: current
---

# Run and inspect one step on its own

## Purpose

The caller executing or checking one step without a graph evaluation uses this capability to run it directly, inspect its own outcome, and cancel its current execution; without it, every standalone check needs a full evaluation.

---

A caller may run one step alone to check it, rehearse an input change, or use it outside a graph. The caller needs its own outcome, a bounded wait, and cancellation that affects only the current execution.

**The request** is "run this one step by itself, tell me its own outcome, and let me stop waiting or cancel its current execution."

**The goal** is one fresh direct execution from available inputs returning exactly what the step produced, with bounded inspection and cancellation limited to that current execution.

**The observable outcome** is that a caller can run and inspect one step alone without dependency evaluation, then cancel only its current execution while other work remains undisturbed.

1. Running alone executes the step directly and freshly every call, never evaluates dependencies or starts a graph evaluation; declared inputs must be plain values or settled value outcomes, and a pending, failed, or cancelled input is unavailable and reports an error with the step unrun.
2. The step returns exactly what it produced, including returned pending work as itself, with no implicit resolution or scheduling. Reading reports the step's own outcome — value, failure, cancellation, or still running — and repeated reads give the same outcome without rerunning; a failed step exposes no successful value.
3. A wait beyond its bound times out without stopping the step; timeout bounds the wait, not the work.
4. Cancellation targets only the current execution and leaves other work untouched. For each execution, body start and cancellation have one order; if cancellation wins, the body never runs and emits no lifecycle observations. With no current execution, cancellation is a harmless, non-sticky no-op, and a later fresh run remains allowed. Settled outcomes survive repeated or post-completion cancellation.
5. Active Python work becomes logically cancelled without preemption or waiting; retries stop, late results are discarded, and side effects may continue. Active engine-started process work is terminated and reaped before cancellation returns.

**Where it fits.** Composing and evaluating a graph is (Compose and evaluate a dependency graph) `CP-066`; changing inputs or state is (Control re-evaluation of a graph) `CP-092`; inspecting the graph is (Inspect and validate a graph) `CP-088`; attempt limits are (Set retry and time limits on a step) `CP-090`; lifecycle observations are (Observe a step's lifecycle) `CP-089`; cancelling a whole evaluation is (Cancel an evaluation) `CP-097`.

**Where it strains.** Running alone never evaluates a graph, reuses shared work, or resolves returned pending work; a caller wanting a returned pending result's final value needs a graph evaluation. A timeout bounds the wait, not the work, and reading never starts a step that no run requested. Running alone gives no concurrency bound or evaluation-wide cancellation.
