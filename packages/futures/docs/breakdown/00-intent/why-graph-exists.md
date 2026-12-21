---
id: INFO-051
type: info
title: Why futures exists
summary: A futures library over concurrent.futures so a future can be both an input and an output of another future, a bounded attempt can actually be stopped, and waiting, cancellation, composition, and returned-work resolution arrive ready-made; policy, run identity, and audit stay with the caller
date: 2026-12-18
status: current
---

# Why futures exists

## Purpose

The engineer deciding whether to build dependency-ordered or process-bounded work on this package uses this node to see why it exists and where its responsibility ends; without it, a futures wrapper is mistaken for a scheduler or an audit layer.

---

`sequence_extensions.futures` exists because `concurrent.futures` leaves the awkward parts of composition to the caller. The standard futures carry a value that will arrive, not a dependency edge between two pieces of work, so a caller who needs one future's result inside another must block on it and loses the ordering. `RecursiveFuture` is the missing wrapper: a future passed as an argument is detected when the graph is evaluated or run, and its result is substituted before the function runs. A `RecursiveFuture` or plain `Future` returned from a function is kept as that node's exact result; when a graph is evaluated, the pool resolves returned `RecursiveFuture` and plain `Future` chains recursively to the final value at the root and for dependency inputs, without occupying a worker. One future is therefore both an input and an output of another future.

The library also covers the mechanics around that composition. It settles a future once and swallows the cancellation race; `process=True` runs one bounded attempt per callable in a child process, so a timeout, retry, or cancel can actually stop the work; and waiting, cancellation, and returned-work resolution are the library's concern rather than something every caller re-derives. The future, graph, and pool surfaces are one facet of the library, not its whole reason.

The library is a product of its own; callers reach it through its public surfaces. Scheduling and result resolution live here; the caller's own run layer keeps policy precedence, run identity, and audit, so the library offers execution primitives, not run-layer decisions. A step remains an ordinary Python function, so no workflow model is introduced.

It refuses three things:

1. The runtime dependency set stays empty; the standard library is the only support.
2. The package imports and declares no sibling; the one-way rule and the layer order live in the repository architecture document ([`__init__.py:1`](packages/futures/src/sequence_extensions/futures/__init__.py:1)).
3. It is not a scheduler, a persistence store, a workflow language, or an audit log; those belong to a surrounding product or to recipes around it.

Success means a caller can express a dependency graph, resolve a returned pending result during evaluation, bound and inspect a result, run a bounded attempt in a child process, change an input or policy and re-run affected steps, and view a graph's declared and recorded returned shape.

The limits follow from that scope. Parallelism is in process and bounded; it is not distributed. A wait timeout bounds only the wait, not the step; `process=True` is the path when work already started must be stoppable. Failures propagate to the caller, who owns the payload and its meaning. The library keeps no execution history; policy precedence, run identity, audit, and judging outcomes stay with the caller's own run layer.
