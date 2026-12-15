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

**The evidence** is `packages/flow/tests/test_run.py:253` —
`test_dependencies_instances_and_skips_keep_identity`, where two `make`
submissions carry instances 1 and 2, the join's dependencies name both, and a
skipped child keeps instance 1 and its dependency identity;
`packages/flow/tests/test_acceptance.py:184`, where a retried case keeps
instance 3 across both attempts and dependency entries name instances 5 and 3.

**Where it fits.** The complete record that carries these fields is
(Audit a run) `CP-020`; the policy each occurrence ran under is
(See the policy an attempt actually used) `CP-078`; the paths that failed are
(Read the failure set of a run) `CP-079`; matching and identity limits are
(Match a result or failure to its occurrence) `CP-081`.

**Where it strains.** Identity limits are (Match a result or failure to its occurrence) `CP-081`.
