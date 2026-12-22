---
id: INFO-051
type: info
title: Why futures exists
summary: A futures library where a pending result can be both an input and an output, isolated attempts can be stopped, and single-step, graph, and evaluation capabilities arrive ready-made while run-layer policy precedence, identity, and audit stay with the caller
date: 2026-12-22
status: current
---

# Why futures exists

## Purpose

The engineer deciding whether to build dependency-ordered or isolated work on this package uses this node to see why it exists and where its responsibility ends; without it, a futures wrapper is mistaken for a scheduler or an audit layer.

---

`sequence_extensions.futures` exists because the standard futures library leaves the awkward parts of composition to the caller. A standard future carries a value that will arrive, not a dependency edge between two pieces of work, so a caller who needs one result inside another must block on it and loses the ordering. This library makes a future both an input and an output: a pending result passed as an argument becomes a dependency edge, and a pending result returned from a step is resolved to its final value at the root and in dependency inputs without occupying a worker.

The library's capability groups cover one step, graph relationships, and evaluation. A caller can run, inspect, and cancel one step on its own; observe its lifecycle without changing its body, with observer failure harmless; set retry and time limits, rejecting invalid declarations and stopping isolated timed-out work; inspect and validate a graph in dependency order without running it, failing visibly on a cycle; trace the origin of a failure for a step that did not run; compose and evaluate a dependency graph with shared steps run once, unchanged work reused, returned work resolved, and failures isolated; control re-evaluation by changing an input, clearing a step's state, or forcing a rerun so only affected work reruns and stale results cannot overwrite; and cancel one evaluation's active and pending work while unrelated scopes continue.

The library is a product of its own whose public surfaces are its contract. Scheduling, result resolution, and attempt mechanics live here; the caller's run layer keeps policy precedence, run identity, and audit, so the library offers execution primitives, not run-layer decisions. A step remains an ordinary Python function, so no workflow model is introduced.

It refuses three things:

1. The runtime dependency set stays empty; the standard library is the only support.
2. The package depends on no other package; the one-way rule and layer order live in the repository architecture document.
3. It is not a scheduler, a persistence store, a workflow language, or an audit log; those belong to a surrounding product or to recipes around it.

Success means a caller can express a dependency graph, observe a step's lifecycle, resolve returned pending work, bound, inspect, and cancel a result, stop an isolated attempt, inspect and validate a graph, trace a failure's origin, re-run only affected work, cancel an evaluation's active and pending work, and view a graph's declared and recorded returned shape.

The limits follow from that scope. Parallelism is within one machine and bounded; it is not distributed. A wait timeout bounds only the wait, not the step, and isolated execution is the path when work already started must be stoppable. Failures propagate to the caller, who owns the payload and its meaning. The library keeps no execution history; policy precedence, run identity, audit, and judging outcomes stay with the caller's run layer.
