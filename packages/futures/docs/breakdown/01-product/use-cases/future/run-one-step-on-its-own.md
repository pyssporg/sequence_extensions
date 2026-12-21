---
id: CP-093
type: capability
title: Run and inspect one step on its own
summary: Run one step directly from available inputs, fresh on every call, inspect its own outcome with a bounded wait, and cancel that step without touching other work.
date: 2026-12-18
status: current
---

# Run and inspect one step on its own

## Purpose

The caller executing or checking one step without a graph evaluation uses this capability to run it directly, inspect its own outcome, and cancel it; without it, every standalone check needs a full evaluation.

---

A caller may run one step alone to check it, rehearse an input change, or use it outside a graph, then need its result now, wait only briefly, know why no value appeared, or cancel that step. Running alone never starts or evaluates dependencies; declared inputs must already be available as a plain value or settled value outcome, and an input future that is pending, failed, or cancelled is unavailable and reports an error with the step unrun. Reading reports the step's own outcome — a value, a failure, a cancellation, or still running — and never reruns it; a returned pending result is reported as itself, and resolving it belongs to (Compose and evaluate a dependency graph) `CP-066`. A wait that exceeds its bound times out without stopping the work, and cancelling one step before it starts, during a run, or after it finishes leaves other work untouched.

**The request** is "run this one step by itself, tell me its own outcome, and let me stop waiting or cancel it."

**The goal** is one fresh direct execution from available inputs returning exactly what the step produced, with bounded inspection and cancellation of that step alone.

**The observable outcome** is that a caller can run one step alone, receive its exact result including any returned pending work, bound a wait, distinguish value, failure, cancellation, or still running, read again without rerunning, and cancel that one step without disturbing other work.

1. Running alone executes the step directly and freshly every call, never evaluates dependencies or starts a graph evaluation; declared inputs are used as given, and a pending, failed, or cancelled future input is unavailable and reports an error with the step unrun.
2. The step returns exactly what it produced, including returned pending work as itself, with no implicit resolution or scheduling.
3. A read reports the step's own outcome — value, failure, cancellation, or still running — and reading again gives the same outcome without rerunning; a failed step exposes no successful value.
4. A wait beyond its bound times out without stopping the step; timeout bounds the wait, not the work.
5. Cancelling one step before it starts prevents it running, during a run ends it cancelled, and after it finishes keeps its result; cancelling leaves upstream and independent work untouched, while cancelling a whole evaluation is (Cancel an evaluation and its pending work) `CP-097`.

**Where it fits.** Composing and evaluating a graph is (Compose and evaluate a dependency graph) `CP-066`; changing inputs or state is (Control re-evaluation of a graph) `CP-092`; inspecting the graph is (Inspect and validate a graph) `CP-088`; attempt limits are (Set retry and time limits on a step) `CP-090`; lifecycle observations are (Observe a step's lifecycle) `CP-089`; cancelling a whole evaluation is (Cancel an evaluation and its pending work) `CP-097`.

**Where it strains.** Running alone never evaluates a graph, reuses shared work, or resolves returned pending work; a caller wanting a returned pending result's final value needs a graph evaluation. A timeout bounds the wait, not the work, and reading never starts a step that no run requested. Running alone gives no concurrency bound or evaluation-wide cancellation.
