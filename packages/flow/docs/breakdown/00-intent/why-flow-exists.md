---
id: INFO-056
type: info
title: Why flow exists
summary: Declared policy, run identity, and one complete JSON-lines log are one engine reason; a campaign stays verifiable after it runs
date: 2026-12-21
status: current
---

# Why flow exists

## Purpose

The engineer placing a change in the executor uses this node to see why declared policy, run
identity, and one log are one engine reason; without it, the reason splits and verification stops.

---

`flow` exists because a campaign must stay verifiable after it runs. Audit, declared policy, and run
identity are one thing: one run boundary, one bounded pool, one verdict, and one complete JSON-lines
log carrying the declared policy and every attempt's identity. `futures` resolves the order; `flow`
adds the run around it and keeps each step an ordinary function, so no second execution model appears.

A flow graph is constructed by a `FlowExecutor`, a run returns a `Run`, and the log writes `run_start`,
one `node` record per attempt, then `run_end`. `@node` policy — `retries`, `retry_delay_seconds`,
`timeout`, `save_payloads` — resolves through explicit code overrides, plan policy, `@node` keywords, and the built-in
default; each `node` record carries that effective policy beside the attempt's `path`, `instance`, and
`attempt`, so the log alone shows which occurrence ran, under what policy, and how many attempts it took.

Splitting the three loses the point: policy alone leaves a declared retry with no record of what it did
on the attempt that used it; log alone shows attempts but not the policy that produced them; identity
alone names an occurrence whose verdict lives in another file. Each piece is evidence for the others,
so only one boundary owning the pool, policy resolution, and log keeps them attached.

The same guarantees serve the flow author (policy, dependency edges, one run log; scheduling, packaging,
and a user interface stay outside) and the host embedder (the engine API in another tool; a command line
and a user interface stay outside). Before execution, `FlowExecutor.export_plan` yields the `flow-plan/3`
document of the graph and its resolved policy node, `FlowExecutor.lazy_root(node, plan=...)` creates the root handle, and
`FlowExecutor.construct(handle, plan=...)` loads the graph from it to run, so the pre-run plan and post-run log describe one campaign. What the engine
refuses and how success is measured is (What flow refuses and the success measure) `INFO-057`.
