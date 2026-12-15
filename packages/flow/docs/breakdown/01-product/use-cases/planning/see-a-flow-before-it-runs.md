---
id: CP-031
type: capability
title: See a flow before it runs
summary: The complete pre-run shape, how many copies of each step run, and every settable input with its type, required flag, and default, as one plan; nothing executed and no run record written
date: 2026-11-13
status: current
---

# See a flow before it runs

## Purpose

A non-programmer handed a predefined campaign uses this capability to see the
run's full shape and inputs before it starts; without it, the only way to learn
what will run is to start it.

---

A non-programmer handed a predefined campaign asks what the run will do before
it starts: which steps, in what order, how many copies of each, and what can be
tuned. The answer is one plan that describes the whole shape and the policy
that will apply. The plan is a description, not a run: producing it executes no
step, touches no run data, and writes no run record.

**The request** is "show me what this run will do before it starts" — which
steps, in which order, how many copies of each.

**The goal** is a complete picture of the run's shape, with no step executed, no
data touched, and no run record written.

**The observable outcome** is one plan listing every step the run would take, in
run order, with each step, the policy that will apply, and what it waits on
visible; how many copies of a repeated step will run is visible; the same flow
and inputs give the same plan; and producing it executes no step's work, touches
no run data, and writes no run record.

1. Every step the run would take appears once, in run order, with the policy
   that will apply.
2. A verifier can see which step waits on which and how many copies of a
   repeated step will run.
3. The same flow and inputs produce the same plan every time.
4. Producing the plan executes no step's work, touches no run data, and writes
   no run record.
5. The plan describes one run for the inputs it was given; changing the inputs
   can change the shape, and the run record remains the executed truth (See what
   a run did) `CP-024`.

The settable inputs with their type, required flag, and default are (See the settable inputs of a flow before a run) `CP-086`.

**The evidence** is `packages/flow/tests/test_plan_document.py` —
`test_export_deterministic_and_writes_plain_json`; `packages/flow/tests/test_plan_schema.py`.

**Where it fits.** This leaf owns the pre-execution visibility need: the
complete shape and copy count before any step runs. Choosing values for the
inputs is (Override an input for one node occurrence) `CP-033`.

**Where it strains.** The plan is only as complete as the work the inputs
determine, and what a run actually did is (See what a run did) `CP-024`.
