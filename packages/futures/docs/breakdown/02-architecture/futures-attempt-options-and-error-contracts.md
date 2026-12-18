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

Attempt options are reserved keyword-only names on `RecursiveFuture`; a callable argument with one is unsupported, and `override(**named)`, `reset_input(name)`, and `override_arguments(...)` reject those names with `TypeError` before mutation; `reset_arguments()` restores the construction arguments (`packages/futures/src/sequence_extensions/futures/_internal/arguments.py:1`). `process` selects the child-process mode; the policy options are:

| Option | Scope, default | Meaning |
| --- | --- | --- |
| `policy` | `RecursiveFuture`, `None` | `AttemptPolicy` bundle; not both with flat options |
| `process` | `RecursiveFuture`, `False` | Pool thread; `True`: child-process attempt engine |
| `timeout` | `RecursiveFuture`, `None` | Per-attempt limit in seconds |
| `retries` | `RecursiveFuture`, `0` | Extra attempts after the first |
| `retry_delay` | `RecursiveFuture`, `0.0` | Seconds between attempts; wakes on cancel |
| `on_attempt` | `RecursiveFuture`, `None` | Per-attempt `(attempt, status, error, duration)` callback |
| `guard` | `RecursiveFuture`, `None` | `guard(future)` before `result()`/`exception()` blocks on a not-yet-done or cleared step |
| `on_start` | `RecursiveFuture`, `None` | Once per node execution, before the body starts |
| `on_end` | `RecursiveFuture`, `None` | Once per node execution, at settlement |
| `on_error` | `RecursiveFuture`, `None` | Once per failing node, before `on_end`; not on cancel |

With `process` `True`, each attempt runs after its dependencies resolve; thread mode `timeout` uses `run_with_timeout`, process mode kills the child; `on_attempt` receives `(attempt, status, error, duration)` once per attempt with status in `{"ok", "error", "timeout", "cancelled"}` and swallows callback exceptions. Lifecycle hooks `on_start`/`on_end`/`on_error` fire on `RecursiveFuture` once per execution (not per attempt): `on_start` fires when the node begins (before the body), a failing node fires `on_error(node, error)` immediately before `on_end`, and any terminal settlement fires `on_end`; post-start cancellation fires `on_start` then `on_end` with no `on_error`, pending or pre-start cancellation and cancellation from a failed dependency fire nothing, and every fresh execution, including repeated `run()` calls and re-execution after an override or reset, fires them again; they are swallowed on exception and run on the settling thread. `guard` runs before `result()`/`exception()` blocks on a node with no current done outcome (unrun, cleared, or still running) and may raise to reject the wait; it does not run for `run()`. Validation mirrors the process engine: non-positive or non-finite `timeout`, negative `retries`/`retry_delay` raise `ValueError`; non-callable `on_attempt`, `on_start`, `on_end`, `on_error`, or `guard` raises `TypeError`. `RecursiveFuture.cancel()` is idempotent, cancels pending nodes before dispatch, ends a running thread node cancelled with its cancel flag set (late results discarded) or kills a running process child, cascades to dependents, leaves upstream untouched, and returns `False` once the node is done. A `SystemExit` or `KeyboardInterrupt` from a node body arrives wrapped in `RuntimeError`. A step's `result`/`run` are exactly its body result, including a returned `RecursiveFuture` or plain `Future`; inline execution never resolves or schedules returned work. Under a pool, `submit` returns an `Evaluation` handle and `result` waits on its resolved outcome; returned chains resolve recursively at root and dependency inputs, inner failure or cancellation cancels dependents, returned-work cycles raise `CycleError`, and process mode still rejects a future return with `TypeError`. Exact raises are in the reference. Stable error contracts:

| Situation | Error |
| --- | --- |
| No function, non-callable hooks, process-mode future return | `TypeError` |
| Invalid `max_workers` or attempt option | `ValueError` |
| Step read before a run/evaluation or after clearing/invalidating; pool entered twice | `RuntimeError` |
| Wait expires; read cancelled node | `TimeoutError`; `CancelledError` |
| Dependency fails/cancels | dependent cancelled; read raises `CancelledError` |
| Cyclic graph (run, snapshot, validate, resolution) | `CycleError("dependency cycle detected")` |
| Node function raises | its exception propagates |
| Non-callable lifecycle hook or `guard`/`on_attempt` | `TypeError` |
| Reserved name in override/reset or override_arguments | `TypeError` |
| Unknown parameter in override/reset (no `**kwargs`) | `TypeError` |

Named override and per-name reset reject reserved and unknown names with `TypeError` before mutation. Override or reset invalidates the stored outcome and failure origin; a read before the next run or evaluation raises plain `RuntimeError` rather than exposing the earlier result. A change or reset during a running evaluation is allowed: the running attempt finishes with its starting snapshot; the next evaluation selectively re-runs the changed target and downstream dependents, reusing settled upstream. Resetting an active override counts as a change; `override_arguments`/`reset_arguments` work at any time and follow the same path. Reading `result()` or `exception()` before a run/evaluation, after clearing, or after an input change raises `RuntimeError`; use `pool.result`, `pool.submit`, or `run()`. A step returning pending work succeeds with that object; pool resolution unwraps it.
