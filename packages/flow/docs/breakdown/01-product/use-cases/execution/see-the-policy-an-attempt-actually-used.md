---
id: CP-078
type: capability
title: See the policy an attempt actually used
summary: Each executed record names the effective retries, delay, and timeout and, field by field, whether they came from the node, run defaults, a plan override, or the built-in default
date: 2026-12-14
status: current
---

# See the policy an attempt actually used

## Purpose

The engineer checking why an attempt retried or timed out uses this capability to
read the effective policy and each value's origin; without it, a value in the
record cannot be traced to code, run defaults, a plan override, or the built-in
default.

---

Each executed `node` record carries the effective `policy` — `retries`,
`retry_delay_seconds`, and `timeout` — and a `source` mapping per field: `node`
for an explicit `@node` keyword, `flow` for run defaults, `plan` for a per-node
override, and `builtin` for the fallback.

**The request** is "what policy did this attempt actually run under, and where did
each value come from?"

**The goal** is to read one record and know both the three effective values and
their origin, without opening the code or guessing which layer supplied them.

**The observable outcome** is that every executed node record carries three policy
values and three sources; the fields of one attempt may mix sources, while a plan
override sets all three to `plan`.

1. Each executed `node` record carries the effective `retries`,
   `retry_delay_seconds`, and `timeout`.
2. `policy.source` maps each of those fields to `node`, `flow`, `plan`, or
   `builtin`.
3. Precedence is plan override over explicit `@node` keyword over run defaults
   over the built-in default; below a plan override, each field resolves on its
   own, so one attempt can mix sources.
4. A plan per-node override sets all three sources to `plan`, including fields
   the override does not name.
5. A skipped record carries no executed policy, and the reader does not invent
   one for it.

**The evidence** is `packages/flow/tests/test_run.py:360` —
`test_node_policy_records_values_and_per_field_source`, which asserts a mixed
`node`/`flow` source map and then a plan override with all three sources `plan`;
`packages/flow/tests/test_acceptance.py:185`, which asserts
`policy.source.retries` is `node` on every retried simulate attempt;
`packages/flow/tests/test_run.py:439` —
`test_fanout_records_carry_distinct_instances_and_skips_keep_dependencies`, where
a skipped record carries no `policy`.

**Where it fits.** The plan override that can outrank code policy is
(Set a flow's parameters outside the code) `CP-026`; the record that carries the
policy is (Audit a run) `CP-020`; the occurrence it applied to is
(Identify one occurrence among repeats) `CP-077`.

**Where it strains.** `source` names where a value came from, not whether the
caller intended that origin. A plan override is all-or-nothing: one field named
in the override still reports `plan` for the two it did not name.
