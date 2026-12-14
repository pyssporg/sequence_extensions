---
id: CP-077
type: capability
title: Identify one occurrence among repeats
summary: A repeated submission is told apart by its 1-based instance within one name and path, so each result or failure lands on the occurrence that produced it
date: 2026-12-14
status: current
---

# Identify one occurrence among repeats

## Purpose

The engineer reading a fan-out's results uses this capability to map each result
or failure to the occurrence that produced it; without it, repeated submissions
of one name collapse into one indistinguishable record.

---

A fan-out submits the same node name many times; the reader maps each result and
failure to its occurrence by `instance`, the 1-based position among submissions
sharing `(node, path)`, alongside `path` and `attempt`.

**The request** is "which of the repeated submissions produced this result, and
which produced this failure?"

**The goal** is to give every occurrence of one name a stable identity, so a
result or failure is matched to its submission rather than to the order records
happen to appear.

**The observable outcome** is that every record for a submitted node carries the
`path`, `instance`, and `attempt` triple; three submissions of one name under one
path are numbered 1, 2, and 3, and a retried occurrence keeps its `instance`
while its `attempt` advances.

1. Every record for a submitted node carries its `path`, `instance`, and
   `attempt`; `instance` is 1-based among submissions sharing `(node, path)`.
2. Three submissions of one name under one path carry `instance` 1, 2, and 3 in
   submission order.
3. A retried occurrence keeps one `instance` and advances `attempt`; the two
   attempts remain one occurrence.
4. The same name under different `path`s is told apart by `path`; an `instance`
   number alone does not distinguish them.
5. A result or failure is matched to one occurrence without depending on record
   order or on the order results finished.

**The evidence** is `packages/flow/tests/test_run.py:439` —
`test_fanout_records_carry_distinct_instances_and_skips_keep_dependencies`, where
three leaves carry instances 1, 2, 3 and a skipped dependent keeps its instance;
`packages/flow/tests/test_acceptance.py:184`, where a retried case keeps
instance 3 across both attempts and dependency entries name instances 5 and 3;
`packages/flow/tests/test_runlog_tools.py:430` —
`test_diff_matches_fanout_by_instance_not_occurrence_order`;
`packages/flow/tests/test_runlog.py:260` —
`test_reference_mode_orders_identical_inputs_by_instance`.

**Where it fits.** The complete record that carries these fields is
(Audit a run) `CP-020`; the policy each occurrence ran under is
(See the policy an attempt actually used) `CP-078`; the paths that failed are
(Read the failure set of a run) `CP-079`.

**Where it strains.** `instance` numbers only within one `(node, path)`, so a
reader that ignores `path` pairs the wrong occurrences. The record names the
occurrence the engine submitted; it does not label the caller's payload with
that identity.
