---
id: INFO-051
type: info
title: Why graph exists
summary: A thin wrapper over Python futures so a future can be both an input and an output of another future, keeping scheduling and result forwarding apart from policy, identity, and audit
date: 2026-12-10
status: current
---

# Why graph exists

## Purpose

The engineer deciding whether to build dependency-ordered work on this package uses this node to see why it exists and where its responsibility ends; without it, a future-as-argument wrapper is mistaken for a scheduler or an audit layer.

---

`graph` exists because `concurrent.futures` cannot express a future as an argument to another future. The standard futures carry a value that will arrive, not a dependency edge between two pieces of work, so a caller who needs one future's result inside another must block on it and loses the ordering. `GraphFuture` is the missing wrapper. A future passed as an argument is detected when the graph is bound, and its result is substituted before the function runs; `GraphFuture.result` then returns the settled value. A `GraphFuture` or plain `Future` returned from a function is chained onto the node, and its result is forwarded as the node's own result. One future is therefore both an input and an output of another future.

The package also enforces a separation. Scheduling and result forwarding live here; policy, run identity, and audit stay with the caller. A step remains an ordinary Python function, so no workflow model is introduced.

It refuses three things:

1. The runtime dependency set stays empty; the standard library is the only support.
2. The package imports and declares no sibling; the one-way rule and the layer order live in the [architecture document](/docs/architecture.md) ([`graph_future.py:1`](/packages/graph/src/sequence_extensions/graph/graph_future.py)).
3. It is not a scheduler, a persistence store, a workflow language, or an audit log; those belong to a surrounding product or to recipes around it.

Success means a caller can express a dependency graph, chain a returned pending result, bound and inspect a result, and run independent evaluations in one process without interference — each covered by `packages/graph/tests/` and the runnable tour in `packages/graph/examples/graph_futures.py`.

The limits follow from that scope. Parallelism is in process and bounded; it is not distributed. A wait timeout bounds only the wait, not the step. Failures propagate to the caller, who owns the payload and its meaning. Declared retry, task timeout, and the run record stay outside.
