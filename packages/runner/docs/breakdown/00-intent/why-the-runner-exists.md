---
id: INFO-057
type: info
title: Why the runner exists
summary: The headless run API is the core unit, and every command-line or other frontend is an adapter over it
date: 2026-12-14
status: current
---

# Why the runner exists

## Purpose

The change engineer deciding where a runner change belongs uses this node to see the package's core and its refusal boundary; without it, adapter logic and engine logic drift into the runner.

---

`runner` exists because a run must be startable from outside the flow code. Its core unit is the headless run API in `sequence_extensions.flow_runner.headless`: it loads a module, selects a flow, gates only current v4 input, and returns a `HeadlessRun` (`headless.py:106`, `headless.py:327`), or resolves the effective `auto_resolve` frontier or a selected occurrence into a `HeadlessInspection` with an enlarged v4 plan and no run log (`headless.py:136`, `headless.py:382`). The `flow-runner` CLI is one adapter over that API (`reference.md:27`); other frontends are adapters built by their own distributions.

The integrator or pipeline owner drives a run through this API when the flow code is written elsewhere: the caller supplies the module, the flow name, the plan or its seed, and gets back the plan and the run with its log path. The caller stays in Python or a host program; it does not import the flow's nodes.

It refuses three things:

1. It re-derives no engine logic. The current `flow-plan/4` schema, unvalidated display restore, code synchronization, execution, node policy, and run log stay in the engine, and the runner calls their public classes and functions (`FlowExecutor`, `FlowGraph`, `Run`, `RunLog`).
2. It is not an execution engine. It composes module loading, selection, the schema gate, and the call into the engine; it adds no second execution model.
3. It does not invent root selection. A v4 document's real root selects the flow and an explicit name must match; older markers fail before any body (`reference.md:21`).

Success means the same headless API serves every adapter without a copy of its logic, and `pytest packages/runner/tests` covers it.
