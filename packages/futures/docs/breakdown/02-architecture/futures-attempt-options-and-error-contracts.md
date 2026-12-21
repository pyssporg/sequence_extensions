---
id: INFO-054
type: info
title: Futures attempt options and error contracts
summary: Attempt options on RecursiveFuture, their validation and cancel behaviour, and the stable error contracts for the futures surface including named override and reset
date: 2026-12-18
status: current
---

# Futures attempt options and error contracts

## Purpose

The caller configuring attempts or handling errors on a graph future uses this node for the reserved option names, defaults, and stable error types; without it, option spelling and exception classes are guessed.

---

Attempt options are reserved keyword-only names on `RecursiveFuture`; callable arguments carrying one are unsupported. `override`, `reset_input`, `override_arguments` reject reserved names with `TypeError` before mutation; `reset_arguments()` restores construction arguments (`packages/futures/src/sequence_extensions/futures/_internal/arguments.py:1`). Policy options:

| Option | Scope, default | Meaning |
| --- | --- | --- |
| `policy` | step, `None` | `AttemptPolicy` bundle; exclusive with flat options |
| `process` | step, `False` | Pool thread; `True`: child-process engine |
| `timeout` | step, `None` | Per-attempt limit (seconds) |
| `retries` | step, `0` | Extra attempts after the first |
| `retry_delay` | step, `0.0` | Seconds between attempts; wakes on cancel |
| `on_attempt` | step, `None` | Per-attempt callback `(attempt, status, error, duration)` |
| `guard` | step, `None` | Reject wait: `guard(future)` before blocking `result()`/`exception()` |
| `on_start` | step, `None` | Before the body starts |
| `on_end` | step, `None` | Once per execution, at settlement |
| `on_error` | step, `None` | Once per failing node, before `on_end`; not on cancel |
| `on_resolved` | step, `None` | Once per node per pool evaluation when its resolved outcome commits |

Process `True` runs attempts after dependencies resolve and kills the child; thread mode uses `run_with_timeout`. `on_attempt` fires each attempt (status `ok`/`error`/`timeout`/`cancelled`), swallowing callback exceptions. Lifecycle hooks fire once per execution: `on_start` before the body; `on_end` at any terminal settlement, after `on_error(node, error)` on failure; post-start cancellation runs `on_start` then `on_end` without `on_error`; pending, pre-start, and failed-dependency cancellation run nothing; fresh executions after override/reset fire them again; hook exceptions are swallowed. `on_resolved(step, status, value, error, origin)` fires once per node per pool `Evaluation` when that node's resolved outcome commits (status `ok` with the resolved value, `error` with the normalized exception, or `cancelled` with `error=None`; `origin` is a public `FailureOrigin` for a cause or `None`), outside the evaluation lock after outcome delivery; exceptions are swallowed and direct `run()` never fires it. `guard` runs before `result()`/`exception()` blocks on a node without a current done outcome (unrun, cleared, running), may raise to reject the wait, and does not run for `run()`. Non-positive/non-finite `timeout` and negative `retries`/`retry_delay` raise `ValueError`; non-callable `on_attempt`, hooks, `guard` raise `TypeError`. `cancel()` is idempotent, cancels pending nodes before dispatch, ends a running thread node cancelled (late results discarded) or kills a process child, cascades to dependents, leaves upstream untouched, returns `False` when done. `SystemExit`/`KeyboardInterrupt` become `RuntimeError`. `result`/`run` are exactly the body result, including a returned future; inline execution never resolves or schedules returned work. Under a pool, `submit` returns an `Evaluation` and `result` waits; returned chains resolve recursively at root and inputs, inner failure cancels dependents, returned-work cycles raise `CycleError`, and process mode rejects a future return with `TypeError`.

`policy` is the frozen `AttemptPolicy`. `override_policy(*, timeout=<omitted>, retries=<omitted>, retry_delay=<omitted>)` is partial: omitted keeps current, explicit `timeout=None` clears, `retries`/`retry_delay` replace theirs; validated through `AttemptPolicy` (bool rejected; `timeout` finite > 0 or `None`; `retries` non-negative int; `retry_delay` finite >= 0; invalid `ValueError`, unknown keyword `TypeError`); failed validation mutates nothing; preserves `on_attempt`; returns self. `reset_policy()` restores construction-time policy including original `on_attempt`, returns self; both bump revision and invalidate target outcome/failure origin. Hooks, `guard`, `on_attempt`, and `process` stay construction-only. Execution snapshots policy at start: a running attempt keeps its start policy; the next uses the new. Input/policy override/reset eagerly clears cached outcomes, failure origin, and execution refs on transitive dependents across declared and returned edges; dependents keep revision, `Outcome` cells, claims; settled `Evaluation` results stay; running evaluations keep start snapshots and claims, so new evaluations can still raise `BusyStepError` until claim release; `force` and reuse semantics are unchanged. `clear_state()` stays local and does not invalidate dependents.

| Situation | Error |
| --- | --- |
| No function, non-callable hooks, or process-mode future return | `TypeError` |
| Invalid `max_workers`, option, or `override_policy` value | `ValueError` |
| Read before run/evaluation or after clear/invalidate; double pool enter | `RuntimeError` |
| Wait expiry; read cancelled node | `TimeoutError`; `CancelledError` |
| Dependency fails/cancels | dependent cancelled; read raises `CancelledError` |
| Cyclic graph (run, snapshot, validate, resolution) | `CycleError("dependency cycle detected")` |
| Node function raises | its exception propagates |
| Reserved/unknown override/reset name; unknown `override_policy` keyword | `TypeError` |

Named override/reset reject reserved/unknown names with `TypeError` before mutation. Resetting an active override counts as a change; `override_arguments`/`reset_arguments` work any time and follow the same path. Reading `result()`/`exception()` before run/evaluation, after clearing, or after input/policy change raises `RuntimeError`; use `pool.result`, `pool.submit`, or `run()`. A step returning pending work succeeds; pool resolution unwraps it. Introspection (`describe_parameters`, `describe_call`, `parameters`) is read-only, returns `()` if uninspectable, and adds no public names.
