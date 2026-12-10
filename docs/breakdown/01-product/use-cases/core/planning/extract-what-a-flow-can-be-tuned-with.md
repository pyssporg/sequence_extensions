---
id: CP-032
type: capability
title: Extract what a flow can be tuned with
summary: A stable list of every input the flow and its steps accept, which are required, and what each defaults to
date: 2026-11-11
status: current
---

# Extract what a flow can be tuned with

## Purpose

An operator tuning a flow they did not write uses this capability to learn every
input the flow accepts, which are required, and what each defaults to; without
it, the only way to find an input is trial, error, or reading the code.

---

An operator tuning a flow they did not write asks what the flow takes, which
inputs are required, and what each defaults to before touching the run. The
answer is a stable list of every input on the flow and its steps, with type,
whether it is required, and its default; a value that arrives from another step
is not an input the operator can set.

**The request** is "tell me every input this flow takes, which are required, and
what each defaults to — before I touch the run."

**The goal** is a stable list of every input the flow and its steps accept, with
type, required or optional, and default — the same list every time for the same
flow.

**The observable outcome** is that the list names every settable input on the
flow and each step, with its type, whether it is required, and its default; a
value supplied by another step does not appear as a settable input; the same
flow gives the same list; and a required input with no default still has to be
supplied before a run.

1. Every settable input on the flow and on each step is listed with its type,
   whether it is required, and its default.
2. An input that arrives from another step is shown as a dependency, not as
   something the operator can set.
3. The same flow always produces the same list.
4. A required input with no default is marked required and must be supplied
   before the run.
5. The list shows defaults, not values from an earlier run; choosing values is
   (Override an input for one node occurrence) `CP-033`.

**The evidence** is `tests/flow/test_plan_document.py`.

**Where it fits.** This leaf owns the pre-execution input survey. It is part of
the pre-run view (See a flow before it runs) `CP-031`, and choosing values for
those inputs is (Override an input for one node occurrence) `CP-033`.

**Where it strains.** The list describes only what can be set before the run; it
does not choose values, and a required input left empty stops the run before it
starts.
