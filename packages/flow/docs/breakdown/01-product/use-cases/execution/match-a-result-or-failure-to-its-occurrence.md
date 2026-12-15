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

The engineer reading a fan-out's results uses this capability to match each result or failure to its path, 1-based instance, and attempt without depending on record order; without it, repeated submissions collapse into one record.

---

A fan-out submits the same node name many times; the reader matches each result
and failure to its occurrence by the `path`, `instance`, and `attempt` triple
carried in every record for a submitted node, without depending on the order
records happen to appear or the order results finished.

**The request** is "which of the repeated submissions produced this result, and
which produced this failure?"

**The goal** is to match a result or failure to one occurrence without depending
on record order or on the order results finished.

**The observable outcome** is that a result or failure is matched to one
occurrence through its `path`, 1-based `instance`, and `attempt`, and repeating
the same submission produces a different `instance`.

1. A result or failure is matched to one occurrence without depending on record
   order or on the order results finished.
2. `instance` numbers only within one `(node, path)`, so a reader that ignores
   `path` pairs the wrong occurrences.
3. The record names the occurrence the engine submitted; it does not label the
   caller's payload with that identity.

**The evidence** is `packages/flow/tests/test_runlog.py:260` —
`test_reference_mode_orders_identical_inputs_by_instance`; the identity contract
itself is (Identify one occurrence among repeats) `CP-077`.

**Where it fits.** The complete record that carries these fields is (Audit a run) `CP-020`; the path-only failure set is (Read the failure set of a run) `CP-079`; the policy each occurrence ran under is (See the policy an attempt actually used) `CP-078`.

**Where it strains.** `instance` numbers only within one `(node, path)`, so a
reader that ignores `path` pairs the wrong occurrences. The record names the
occurrence the engine submitted; it does not label the caller's payload with
that identity.
