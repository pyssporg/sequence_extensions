---
id: CP-016
type: capability
title: Define a flow in Python
summary: An engineer authors a campaign as ordinary Python — functions, calls, returns; no schema, no XML
date: 2026-10-14
status: current
---

# Define a flow in Python

## Purpose

The engineer authoring a sweep campaign uses this capability to express it as
ordinary Python functions and calls; without it, the campaign needs a schema, a
registry, or XML.

---

An engineer authors a sweep campaign as ordinary Python, discovering cases,
simulating each, and aggregating one verdict.

**The request** is "define a campaign in the same language the work is written
in."

**The goal** is to make the module the workflow and its functions the actions,
with no schema, registry, or XML, and to let a node also run alone outside any
campaign like any other function.

**The observable outcome** is that `execute_flow(campaign, ...)` runs the
campaign and returns a `Run` carrying its own result; a node used outside a run
still returns its value and leaves no record; and an impossible policy choice is
rejected at decoration, before any run starts.

**The evidence** is `tests/flow/test_node.py` for decoration forms, inline
execution, and validation; `tests/flow/test_run.py` for run identity, return
value, and default log; and `tests/flow/test_acceptance.py` for the campaign end
to end.

**Where it fits.** The concurrent execution of its nodes is (Run independent
tasks concurrently) `CP-017`; the retry and wall-budget policy is (Retry, back
off, and bound a task) `CP-019`; the run's record is (Audit a run) `CP-020`.

**Where it strains.** How the need is met belongs to (Shipped surface)
`INFO-002` and (Engine design) `INFO-011`.
