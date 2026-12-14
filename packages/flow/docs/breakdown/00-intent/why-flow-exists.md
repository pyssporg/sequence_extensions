---
id: INFO-056
type: info
title: Why flow exists
summary: Plain functions gain policy and one audit log over the graph substrate, without a second execution model
date: 2026-12-10
status: current
---

# Why flow exists

## Purpose

The engineer changing the executor uses this node to see why the engine is its own package and where its responsibility ends; without it, policy and audit logic drift into the graph substrate or a surrounding product.

---

`flow` exists because ordering is not execution. A campaign needs each step to
carry retry, backoff, and timeout policy, each occurrence to keep its own
identity, and every attempt to land in one record. `graph` resolves the order;
`flow` adds those guarantees over it and keeps the step an ordinary function, so
no second execution model appears.

Two users rely on the same guarantees:

| User | What `flow` supplies | What stays outside |
| --- | --- | --- |
| Flow author | Policy, dependency edges, one run log | Scheduling, packaging, UI |
| Host embedder | The engine API in another tool | A command line, a user interface |

Both rely on three properties: a run opens one pool and one log; an independent
step runs concurrently within the bound; and the log is complete the moment
`execute_flow` returns.

It refuses four things:

1. The runtime dependency set stays empty; the standard library is the only
   support.
2. The package imports and declares only the graph substrate; the layer order
   and the one-way rule live in the [architecture document](/docs/architecture.md).
3. It is not a scheduler or a distributed runtime; HPC is reached through
   recipes that submit and poll.
4. It does not replay a run by re-execution; the log proves what ran, and
   re-running is a fresh run.

Success means a flow author writes plain functions, passes futures as arguments,
and gets one diffable JSON-lines log per run without a new dependency;
`packages/flow/tests/` covers the package; the product-wide vision and success
criteria stay at the product level, not here. Parallelism
stays in process and bounded, and the caller owns every payload the engine
forwards.
