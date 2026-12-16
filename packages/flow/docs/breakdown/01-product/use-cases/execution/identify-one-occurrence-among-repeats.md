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

The engineer reading a fan-out's results uses this capability to map each result or failure to the
occurrence that produced it; without it, repeated submissions of one name collapse into one
indistinguishable record.

---

A fan-out submits the same node name many times; the reader maps each result and failure to its
occurrence by `instance`, the 1-based position among submissions sharing `(node, path)`, beside `path`
and `attempt`. The request asks which repeated submission produced the result or failure; the goal
gives every occurrence a stable identity matched to its submission, not record order.

1. Every record for a submitted node carries its `path`, `instance`, and `attempt`, with `instance`
   1-based among submissions sharing `(node, path)`.
2. Three submissions of one name under one path carry `instance` 1, 2, and 3 in submission order.
3. A retried occurrence keeps one `instance` and advances `attempt`; the two attempts remain one occurrence.
4. The same name under different `path`s is told apart by `path`; an `instance` alone does not
   distinguish them.

**Evidence.** `packages/flow/tests/test_run.py:253` has
`test_dependencies_instances_and_skips_keep_identity`, where two `make` submissions carry instances 1
and 2, the join's dependencies name both, and a skipped child keeps instance 1 and its dependency
identity; `packages/flow/tests/test_acceptance.py:184` has a retried case keeping instance 3 across
both attempts and dependency entries naming instances 5 and 3.

The complete record is (Audit a run) `CP-020`; the policy each occurrence ran under is (See the policy
an attempt actually used) `CP-078`; failed paths are (Read the failure set of a run) `CP-079`; identity
limits are (Match a result or failure to its occurrence) `CP-081`.
