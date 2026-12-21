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

An engineer authors a sweep campaign as ordinary Python: discovering cases, simulating each, and aggregating one verdict. Each step is an ordinary function that can run on its own, and the campaign needs no schema, registry, or XML.

**The request** is "define and run the campaign in the language the work is written in."

**The goal** is a campaign expressed as ordinary Python functions, calls, and returns, with every step runnable alone and the whole run returning its result and leaving its record when recording is on.

**The observable outcome** is that the engineer discovers cases, simulates each, and aggregates one verdict in ordinary Python functions, calls, and returns; a step can run on its own and return its value; the whole run returns its result and leaves its complete record when recording is on; and an impossible policy choice is rejected before any run starts, naming the choice. The campaign is Python; external workflow descriptions are outside this capability.

1. Cases are discovered, simulated, and aggregated into one verdict in ordinary Python functions, calls, and returns, with no schema, registry, or XML.
2. A step can run on its own and return its value.
3. The whole run returns its result and leaves its complete record when recording is on.
4. An impossible policy choice is rejected before any run starts, naming the choice.
5. The campaign is Python; a schema, registry, or XML form is out of scope.

**Where it fits.** Its steps are (Run a campaign in parallel within a chosen budget) `CP-017`; retry and wall-clock policy is (Retry, back off, and bound a task) `CP-019`; the record is (Audit a run) `CP-020`; same code and inputs executing the same way is (Verify two runs executed identically) `CP-025`.

**Where it strains.** A campaign is Python; no schema, registry, or XML form is offered. Policy impossibility fails at declaration before work starts.
