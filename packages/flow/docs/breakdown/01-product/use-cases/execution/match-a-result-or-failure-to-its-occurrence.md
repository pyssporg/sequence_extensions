---
id: CP-081
type: capability
title: Match a result or failure to its occurrence
summary: A reader matches a result or failure to its path, 1-based instance, and attempt without depending on record order, while identity limits stay explicit
date: 2026-12-15
status: current
---

# Match a result or failure to its occurrence

## Purpose

The engineer reading a fan-out's results uses this capability to match each result or failure to its
path, 1-based instance, and attempt without depending on record order; without it, repeated
submissions collapse into one record.

---

A fan-out submits the same node name many times; the reader matches each result and failure to its
occurrence by the `path`, `instance`, and `attempt` triple carried in every record for a submitted
node, without depending on record order or the order results finished. The request asks which repeated
submission produced the result or failure; the goal is that match without record order.

1. A result or failure is matched to one occurrence through `path`, 1-based `instance`, and `attempt`,
   and repeating the same submission produces a different `instance`.
2. `instance` numbers only within one `(node, path)`, so a reader that ignores `path` pairs the wrong
   occurrences.
3. The record names the occurrence the engine submitted; it does not label the caller's payload with
   that identity.

**Evidence.** `packages/flow/tests/test_runlog.py:260` has
`test_reference_mode_orders_identical_inputs_by_instance`; the identity contract itself is (Identify one
occurrence among repeats) `CP-077`.

The complete record is (Audit a run) `CP-020`; the path-only failure set is (Read the failure set of a
run) `CP-079`; the policy each occurrence ran under is (See the policy an attempt actually used)
`CP-078`. `instance` numbers only within one `(node, path)`, so a reader that ignores `path` pairs the
wrong occurrences; the record names the occurrence the engine submitted, not the caller's payload.
