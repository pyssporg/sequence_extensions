---
id: CP-078
type: capability
title: See the policy an attempt actually used
summary: Each executed record names the effective retries, delay, and timeout and, field by field, whether they came from a code override, the plan, the node, or the built-in default
date: 2026-12-14
status: current
---

# See the policy an attempt actually used

## Purpose

The engineer checking why an attempt retried or timed out uses this capability to read the effective
policy and each value's origin; without it, a value in the record cannot be traced to a code override,
the plan, the node, or the built-in default.

---

Each executed `node` record carries the effective `policy` — `retries`, `retry_delay_seconds`, and
`timeout` — and a `source` mapping per field: `code` for explicit `flow.override(..., policy=...)`, `plan`
for policy loaded from a plan document, `node` for an explicit `@node` keyword, and `builtin` for the fallback.

The request asks what policy this attempt ran under and where each value came from; the goal is to read
one record and know the three values and their origin without opening code or guessing.

1. Every executed node record carries three policy values and three sources; the fields of one attempt
   may mix sources, and a skipped record carries no executed policy, so the reader does not invent one.
2. `policy.source` maps each field to `code`, `plan`, `node`, or `builtin`.

**Evidence.** `packages/flow/tests/test_run.py:210` has
`test_node_policy_records_values_and_sources`, asserting a mixed source map (`retries` and
`retry_delay_seconds` from `node`, `timeout` from `code`); `packages/flow/tests/test_acceptance.py:183`
asserts `policy.source.retries` is `node` on every retried simulate attempt;
`packages/flow/tests/test_run.py:253` has `test_dependencies_instances_and_skips_keep_identity`, whose
skipped record carries no `policy` (line 302).

The plan override is (Set a flow's parameters outside the code) `CP-026`; precedence is (Resolve policy
precedence field by field) `CP-084`; the record is (Audit a run) `CP-020`; the occurrence is (Identify one
occurrence among repeats) `CP-077`. A source names where a value came from, not the caller's intent `CP-084`.
