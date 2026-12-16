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

The engineer authoring a sweep campaign uses this capability to express it as ordinary Python
functions and calls; without it, the campaign needs a schema, a registry, or XML.

---

An engineer authors a sweep campaign as ordinary Python, discovering cases, simulating each,
and aggregating one verdict. The request is to define the campaign in the language the work is
written in; the goal is a module as workflow and functions as actions, with no schema, registry,
or XML, and a step runnable alone outside any campaign like any other function.

1. The engineer discovers cases, simulates each, and aggregates one verdict in ordinary Python
   functions, calls, and returns, with no schema, registry, or XML.
2. Running the campaign returns its own result and leaves the run's record; a function used
   alone still returns its value and leaves no record.
3. An impossible policy choice is rejected before any run starts, naming the choice.
4. The campaign is Python; a schema, registry, or XML form is out of scope.

**Evidence.** `packages/flow/tests/test_node.py:15` covers how a step is declared, a function
run alone, and invalid policy; `packages/flow/tests/test_run.py:44` covers run identity,
return value, and default record; `packages/flow/tests/test_acceptance.py:107` covers the
campaign end to end.

Its steps are (Run independent tasks concurrently) `CP-017`; retry and wall-budget policy is
(Retry, back off, and bound a task) `CP-019`; the record is (Audit a run) `CP-020`; same code
and inputs executing the same way is (Verify two runs executed identically) `CP-025`. A
campaign is Python; no schema, registry, or XML form is offered.
