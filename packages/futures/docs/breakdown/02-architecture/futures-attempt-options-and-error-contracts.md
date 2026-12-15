---
id: INFO-054
type: info
title: Futures attempt options and error contracts
summary: Attempt options shared by GraphFuture and ProcessFuture, their validation and cancel behaviour, and the stable error contracts for the futures surface
date: 2026-12-15
status: current
---

# Futures attempt options and error contracts

## Purpose

The caller configuring attempts or handling errors on a graph future or process future uses this node for the reserved option names, defaults, and stable error types; without it, option spelling and exception classes are guessed.

---

Attempt options are reserved keyword-only names on `GraphFuture` and `ProcessFuture`; a callable argument with one of those names is not supported. `GraphFuture` adds `process` to select the child-process mode; both accept the shared policy options:

| Option | Applies to | Default | Meaning |
| --- | --- | --- | --- |
| `process` | `GraphFuture` | `False` | Run in the pool thread; `True` runs each attempt through `ProcessFuture` after dependencies resolve (a returned future settles a `TypeError`) |
| `timeout` | both | `None` | Per-attempt limit in seconds; thread mode uses `run_with_timeout`, process mode kills the child |
| `retries` | both | `0` | Extra attempts after the first |
| `retry_delay` | both | `0.0` | Seconds between attempts; the wait wakes on cancel |
| `on_attempt` | both | `None` | `on_attempt(attempt, status, error, duration)` once per attempt, status in `{"ok", "error", "timeout", "cancelled"}`; callback exceptions are swallowed |
| `guard` | `GraphFuture` | `None` | `guard(future)` called before `result()` blocks on a not-yet-done node; raising rejects the wait (generic hook used by flow's deadlock guard) |

Validation mirrors `ProcessFuture`: non-positive or non-finite `timeout`, negative `retries`/`retry_delay` raise `ValueError`; non-callable `on_attempt` or `guard` raises `TypeError`. `GraphFuture.cancel()` is idempotent, cancels pending nodes before dispatch, ends a running thread node cancelled with its cancel flag set (late results discarded) or kills a running process child, cascades to dependents, leaves upstream untouched, and returns `False` once the node is done.

Stable error contracts:

| Situation | Error |
| --- | --- |
| No function supplied | `TypeError` |
| Unbound node read | `UnboundNodeError` (a `RuntimeError`) |
| Result wait expires | `TimeoutError` |
| Cancelled node read | `concurrent.futures.CancelledError` |
| Dependency failed or cancelled | dependent is cancelled; its read raises `concurrent.futures.CancelledError` |
| Cyclic graph | `CycleError("dependency cycle detected")` (a `ValueError`) |
| Node bound to another pool | `AlreadyBoundError` (a `ValueError`) |
| Invalid `max_workers` | `ValueError` |
| Invalid attempt option (`timeout`, `retries`, `retry_delay`) | `ValueError` |
| Non-callable `on_attempt` | `TypeError` |
| Process-mode node returns a future | `TypeError` |
| Pool entered twice | `RuntimeError` |
| Node function raises | its exception propagates |

A `SystemExit` or `KeyboardInterrupt` from a node body arrives wrapped in `RuntimeError`. The reference lists these raises per method, including the exact messages where a message is part of the contract.
