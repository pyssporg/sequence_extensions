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

A non-programmer handed a predefined campaign uses this capability to see the run's full shape
and inputs before it starts; without it, the only way to learn what will run is to start it.

---

A non-programmer handed a predefined campaign asks what the run will do before it starts: which
steps, in what order, how many copies of each, and what can be tuned. The answer is one plan
describing the whole shape and applicable policy; it is a description, not a run: producing it
executes no step, touches no run data, and writes no run record. The request is that pre-run
picture; the goal is a complete picture with no step executed, no data touched, and no record
written.

1. One plan lists every step the run would take in run order, with the policy that will apply,
   what each step waits on, and how many copies of a repeated step will run visible.
2. The same flow and inputs give the same plan; producing it executes no step's work, touches no
   run data, and writes no run record.
3. The plan describes one run for the inputs it was given; changing inputs can change the shape,
   and the run record remains the executed truth (See what a run did) `CP-024`.

The settable inputs with their type, required flag, and default are (See the settable inputs of a
flow before a run) `CP-086`. **Evidence:** `packages/flow/tests/test_plan_document.py:99` has
`test_export_plan_deterministic_and_writes_plain_json`; `packages/flow/tests/test_plan_schema.py:33`
has `test_schema_names_flow_plan_3_and_validates_export_plan`.

This leaf owns the pre-execution visibility need: the complete shape and copy count before any
step runs; choosing values is (Override an input for one node occurrence) `CP-033`. The plan is
only as complete as the work the inputs determine, and what a run actually did is `CP-024`.
