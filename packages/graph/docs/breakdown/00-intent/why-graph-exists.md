---
id: INFO-051
type: info
title: Why graph exists
summary: Dependency-ordered work runs on an ordinary-function substrate with no runtime dependency and no reverse import into the flow product
date: 2026-12-10
status: current
---

# Why graph exists

## Purpose

The engineer deciding whether to build a campaign on the substrate uses this node to see why it exists and where its responsibility ends; without it, substrate facts drift into the flow product or the import direction reverses.

---

`graph` exists because a campaign is a set of steps whose arguments are other
steps' results. Callers declare that shape once; the substrate resolves the
order, runs independent work side by side, and runs shared work once. A step
stays an ordinary function, so no workflow model is introduced.

Two users rely on the same guarantees:

| User | What `graph` supplies | What stays outside |
| --- | --- | --- |
| Flow author | Ordering and forwarding | Policy, identity, retry, audit |
| Direct embedder | A small graph in another tool | Flow product concerns |

Both rely on three guarantees. A result is available once its dependencies are;
a shared dependency runs once; and a returned pending result is forwarded rather
than awaited in a loop.

It refuses three things:

1. The runtime dependency set stays empty; the standard library is the only
   support.
2. The dependency direction is one way, `graph <- flow`: flow imports and
   subclasses the substrate, and the substrate never imports
   `sequence_extensions.flow`
   ([`graph_future.py:1`](/packages/graph/src/sequence_extensions/graph/graph_future.py),
   [`dag.py:12`](/packages/flow/src/sequence_extensions/flow/_planning/dag.py)).
3. It is not a scheduler, a persistence store, a workflow language, or an audit
   log; those belong to the flow product or to recipes around it.

Success means a caller can express a dependency graph, chain a returned pending
result, bound and inspect a result, and run independent evaluations in one
process without interference — each covered by `packages/graph/tests/` and the
runnable tour in `packages/graph/examples/graph_futures.py`.

The limits follow from that scope. Parallelism is in process and bounded; it is
not distributed. A wait timeout bounds only the wait, not the step. Failures
propagate to the caller, who owns the payload and its meaning. Declared retry,
task timeout, and the run record are flow concerns, not substrate guarantees.
