---
id: INFO-056
type: info
title: Why flow exists
summary: Declared policy, run identity, and one complete JSON-lines log are one reason; a campaign stays verifiable after it runs
date: 2026-12-10
status: current
---

# Why flow exists

## Purpose

The engineer placing a change in the executor uses this node to see why declared policy, run identity, and one log are one engine reason rather than separate features; without it, the reason splits and the run stops being verifiable.

---

`flow` exists because a campaign must stay verifiable after it runs. That one need
does not arrive as three features. Audit, declared policy, and run identity are
one thing: one run boundary, one bounded pool, one verdict, and one complete
JSON-lines log that carries the policy a step declared and the identity of every
attempt. `futures` resolves the order; `flow` adds the run around it and keeps each
step an ordinary function, so no second execution model appears.

A flow graph is constructed by a `FlowExecutor`, a run returns a `Run`, and writes the log as JSON
lines: `run_start`, one `node` record per attempt, then `run_end`. The `@node`
policy — `retries`, `retry_delay_seconds`, `timeout` — is resolved through
explicit code overrides, plan policy, `@node` keywords, and the built-in
default, and each `node` record carries that effective policy beside the
attempt's `path`, `instance`, and `attempt`. A reader
can say, from the log alone, which occurrence ran, under what policy, and how
many attempts it took.

Splitting the three loses the point:

| Split | What is lost |
| --- | --- |
| Policy alone | A declared retry has no record of what it did on the attempt that used it |
| Log alone | The record shows attempts but not the policy that produced them |
| Identity alone | Path and attempt name an occurrence whose verdict lives in another file |

Each piece is the evidence for the others. Only one boundary that owns the pool,
the policy resolution, and the log keeps them attached.

The same guarantees serve two users:

| User | What `flow` supplies | What stays outside |
| --- | --- | --- |
| Flow author | Policy, dependency edges, one run log | Scheduling, packaging, a user interface |
| Host embedder | The engine API in another tool | A command line, a user interface |

The graph document keeps that shape before execution: `FlowExecutor.export`
yields the `flow-plan/3` document of the graph and its resolved policy
node, and `FlowExecutor.construct(node, plan=...)` rebuilds the graph from that
document to run it, so the pre-run plan and the post-run log describe one
campaign.

`flow` refuses four things:

1. The runtime dependency set stays empty; the standard library is the only
   support.
2. The package imports and declares only the futures library; the layer order
   and the one-way rule live in the [architecture document](/docs/architecture.md).
3. It is not a scheduler or a distributed runtime; HPC is reached through
   recipes that submit and poll.
4. It does not replay a run by re-execution; the log proves what ran, and
   re-running is a fresh run.

Success means a flow author writes plain functions, passes futures as arguments,
and gets one diffable JSON-lines log per run without a new dependency;
`packages/flow/tests/` covers the package; the product-wide vision and success
criteria stay at the product level, not here. Parallelism stays in process and
bounded, and the caller owns every payload the engine forwards.
