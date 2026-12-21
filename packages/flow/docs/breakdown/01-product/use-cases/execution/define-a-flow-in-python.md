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

The engineer authoring a sweep campaign uses this capability to express it as ordinary Python functions and calls; without it, the campaign needs a schema, a registry, or XML.

---

An engineer authors a sweep campaign as ordinary Python: discovering cases, simulating each, and aggregating one verdict. The engineer wants the campaign in the language the work is written in, with each step also runnable alone like any other function.

**The request** is "define the campaign in the language the work is written in."

**The goal** is a module as workflow and functions as actions, with no schema, registry, or XML, and every step runnable alone outside any campaign.

**The observable outcome** is that the engineer discovers cases, simulates each, and aggregates one verdict in ordinary Python functions, calls, and returns; running the campaign returns its own result and leaves the run's record; a node function called alone yields a lazy handle and running it through the executor returns its value, leaving no record when logging is off; an impossible policy choice is rejected before any run starts, naming the choice. The campaign is Python; external workflow descriptions are outside this capability.

1. Cases are discovered, simulated, and aggregated into one verdict in ordinary Python functions, calls, and returns, with no schema, registry, or XML.
2. Running the campaign returns its own result and leaves the run's complete record.
3. A step function called alone yields a lazy handle, and running it through the executor returns its value and leaves no record when logging is off.
4. An impossible policy choice is rejected before any run starts, naming the choice.
5. The campaign is Python; a schema, registry, or XML form is out of scope.

**Where it fits.** Its steps are (Run independent tasks concurrently) `CP-017`; retry and wall-budget policy is (Retry, back off, and bound a task) `CP-019`; the record is (Audit a run) `CP-020`; same code and inputs executing the same way is (Verify two runs executed identically) `CP-025`.

**Where it strains.** A campaign is Python; no schema, registry, or XML form is offered. Policy impossibility fails at declaration before work starts.
