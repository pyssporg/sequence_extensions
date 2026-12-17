---
id: INFO-054
type: info
title: Futures attempt options and error contracts
summary: Attempt options on GraphFuture, their validation and cancel behaviour, and the stable error contracts for the futures surface including named override
date: 2026-12-17
status: current
---

# Futures attempt options and error contracts

## Purpose

The caller configuring attempts or handling errors on a graph future uses this node for the reserved option names, defaults, and stable error types; without it, option spelling and exception classes are guessed.

---

Attempt options are reserved keyword-only names on `GraphFuture`; a callable argument with one of those names is not supported, and `override(**named)` together with `override_arguments(...)` rejects those names with `TypeError` (`packages/futures/src/sequence_extensions/futures/_internal/arguments.py:27`). `process` selects the child-process mode; the policy options are:

| Option | Scope, default | Meaning |
| --- | --- | --- |
| `policy` | `GraphFuture`, `None` | `AttemptPolicy` bundling `timeout`/`retries`/`retry_delay`/`on_attempt`; pass one or the other, not both |
| `process` | `GraphFuture`, `False` | Pool thread; `True`: private child-process attempt engine per attempt after deps |
| `timeout` | `GraphFuture`, `None` | Per-attempt limit in seconds |
| `retries` | `GraphFuture`, `0` | Extra attempts after the first |
| `retry_delay` | `GraphFuture`, `0.0` | Seconds between attempts; the wait wakes on cancel |
| `on_attempt` | `GraphFuture`, `None` | Per-attempt callback `(attempt, status, error, duration)` |
| `guard` | `GraphFuture`, `None` | `guard(future)` before `result()` blocks |
| `on_start` | `GraphFuture`, `None` | Once per node execution, before the body starts |
| `on_end` | `GraphFuture`, `None` | Once per node execution, at settlement |
| `on_error` | `GraphFuture`, `None` | Once per failing node, as `on_error(node, error)`, immediately before `on_end`; not on cancellation |

With `process` `True`, each attempt runs after its dependencies resolve and a returned future settles a `TypeError`; thread mode `timeout` uses `run_with_timeout`, process mode kills the child; `on_attempt` receives `(attempt, status, error, duration)` once per attempt with status in `{"ok", "error", "timeout", "cancelled"}` and swallows callback exceptions. The lifecycle hooks `on_start`/`on_end`/`on_error` fire on `GraphFuture` once per node execution (not per attempt): `on_start` fires when the node begins (before the body), a failing node fires `on_error(node, error)` immediately before `on_end`, and any terminal settlement fires `on_end`; they are swallowed on exception, run on the settling thread, and are not called for a pending node cancelled before dispatch. `guard` is called before `result()` and `run()` block on a not-yet-done node, raising rejects the wait, and it is the generic hook used by flow's deadlock guard. Validation mirrors the process attempt engine: non-positive or non-finite `timeout`, negative `retries`/`retry_delay` raise `ValueError`; non-callable `on_attempt`, `on_start`, `on_end`, `on_error`, or `guard` raises `TypeError`. `GraphFuture.cancel()` is idempotent, cancels pending nodes before dispatch, ends a running thread node cancelled with its cancel flag set (late results discarded) or kills a running process child, cascades to dependents, leaves upstream untouched, and returns `False` once the node is done. A `SystemExit` or `KeyboardInterrupt` from a node body arrives wrapped in `RuntimeError`. A node whose body returns a `GraphFuture` needs a bound pool to chain it; without one, its future settles `UnboundNodeError` (flow binds with `pool.result`/`pool.bind`, never leaves chains unbound). The reference lists these raises per method, including the exact messages where a message is part of the contract. Stable error contracts:

| Situation | Error |
| --- | --- |
| No function, non-callable `on_attempt`, process-mode future return | `TypeError` |
| Invalid `max_workers` or attempt option (`timeout`/`retries`/`retry_delay`) | `ValueError` |
| Unbound node read; pool entered twice | `UnboundNodeError` (a `RuntimeError`); `RuntimeError` |
| Result wait expires; cancelled node read | `TimeoutError`; `concurrent.futures.CancelledError` |
| Dependency fails/cancels | dependent cancelled; read raises `concurrent.futures.CancelledError` |
| Cyclic graph | `CycleError("dependency cycle detected")` (a `ValueError`) |
| Node bound to another pool | `AlreadyBoundError` (a `ValueError`) |
| Node function raises | its exception propagates |
| Non-callable lifecycle hook or `guard`/`on_attempt` | `TypeError` |
| Reserved option name in `override`/`override_arguments` | `TypeError` naming the reserved name |
| Unknown named parameter in `override` (no `**kwargs`) | `TypeError` naming the parameter |
| Post-bind `override` with target/dependent in-flight | `RuntimeError`; no state change |
| `override` on node not tracked by its bound pool | `RuntimeError`; no state change |
| Legacy `override_arguments`/`reset_arguments` after bind | `AlreadyBoundError` (a `ValueError`) |

Named override rejects reserved and unknown names with `TypeError` before mutation, and a post-bind in-flight target or dependent raises `RuntimeError` before any reset; the tests cover those contracts in `packages/futures/tests/test_override.py:95`, `:102`, `:223`, and `:258`, and the legacy bound refusal in `packages/futures/tests/test_lifecycle.py:106` and `:136`.
