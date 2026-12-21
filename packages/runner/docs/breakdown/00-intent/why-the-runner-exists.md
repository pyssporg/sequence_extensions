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

`runner` exists because a run must be startable from outside the flow code. Its core unit is the headless run API in `sequence_extensions.flow_runner.headless`: it loads a module, selects a flow, gates a `flow-plan/3` document, runs it, and returns a `HeadlessRun` (`headless.py:109`, `headless.py:278`), or resolves the `auto_resolve` frontier or a selected occurrence into a `HeadlessInspection` without a run log (`headless.py:139`, `headless.py:356`). The `flow-runner` CLI is one adapter over that API (`reference.md:27`); other frontends are adapters built by their own distributions.

The integrator or pipeline owner drives a run through this API when the flow code is written elsewhere: the caller supplies the module, the flow name, the plan or its seed, and gets back the plan and the run with its log path. The caller stays in Python or a host program; it does not import the flow's nodes.

It refuses three things:

1. It re-derives no engine logic. The `flow-plan/3` schema, execution, node policy, and run log stay in the engine, and the runner calls their public classes and functions (`FlowExecutor`, `FlowGraph`, `Run`, `RunLog`).
2. It is not an execution engine. It composes module loading, selection, the schema gate, and the call into the engine; it adds no second execution model.
3. It does not decide flow selection inside the plan document. The flow is selected from the module by name, and selection is never read from the document (`reference.md:23`).

Success means the same headless API serves every adapter without a copy of its logic, and `pytest packages/runner/tests` covers it.
