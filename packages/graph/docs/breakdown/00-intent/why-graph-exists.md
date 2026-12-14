---
id: INFO-051
type: info
title: Why graph exists
summary: Dependency-ordered work runs on an ordinary-function substrate with no runtime dependency and no sibling import
date: 2026-12-10
status: current
---

# Why graph exists

## Purpose

The engineer deciding whether to build a campaign on the substrate uses this node to see why it exists and where its responsibility ends; without it, substrate facts drift into a surrounding product or the import direction reverses.

---

`graph` exists because a campaign is a set of steps whose arguments are other
steps' results. Callers declare that shape once; the substrate resolves the
order, runs independent work side by side, and runs shared work once. A step
stays an ordinary function, so no workflow model is introduced.

Two users rely on the same guarantees:

| User | What `graph` supplies | What stays outside |
| --- | --- | --- |
| Campaign author | Ordering and forwarding | Policy, run identity, retry, audit |
| Direct embedder | A small graph inside another tool | A workflow language, persistence, an audit log |

Both rely on three guarantees. A result is available once its dependencies are;
a shared dependency runs once; and a returned pending result is forwarded rather
than awaited in a loop.

It refuses three things:

1. The runtime dependency set stays empty; the standard library is the only
   support.
2. The package imports and declares no sibling; the one-way rule and the layer
   order live in the [architecture document](/docs/architecture.md)
   ([`graph_future.py:1`](/packages/graph/src/sequence_extensions/graph/graph_future.py)).
3. It is not a scheduler, a persistence store, a workflow language, or an audit
   log; those belong to a surrounding product or to recipes around it.

Success means a caller can express a dependency graph, chain a returned pending
result, bound and inspect a result, and run independent evaluations in one
process without interference — each covered by `packages/graph/tests/` and the
runnable tour in `packages/graph/examples/graph_futures.py`.

The limits follow from that scope. Parallelism is in process and bounded; it is
not distributed. A wait timeout bounds only the wait, not the step. Failures
propagate to the caller, who owns the payload and its meaning. Declared retry,
task timeout, and the run record stay outside the substrate.
