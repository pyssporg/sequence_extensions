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

The engineer checking why an attempt retried or timed out uses this capability to
read the effective policy and each value's origin; without it, a value in the
record cannot be traced to a code override, the plan, the node, or the built-in
default.

---

Each executed `node` record carries the effective `policy` — `retries`,
`retry_delay_seconds`, and `timeout` — and a `source` mapping per field: `code`
for an explicit `flow.override(..., policy=...)`, `plan` for the policy loaded
from a plan document, `node` for an explicit `@node` keyword, and `builtin` for
the fallback.

**The request** is "what policy did this attempt actually run under, and where did
each value come from?"

**The goal** is to read one record and know both the three effective values and
their origin, without opening the code or guessing which layer supplied them.

**The observable outcome** is that every executed node record carries three policy
values and three sources; the fields of one attempt may mix sources, and a loaded
plan supplies all three fields, so absent a code override all three sources are
`plan`.

1. Each executed `node` record carries the effective `retries`,
   `retry_delay_seconds`, and `timeout`.
2. `policy.source` maps each of those fields to `code`, `plan`, `node`, or
   `builtin`.
3. Precedence is explicit code override over plan policy over explicit `@node`
   keyword over the built-in default; a code override is field-level, and below
   it `@node` keywords resolve field by field, so one attempt can mix sources.
4. A plan carries a concrete value for all three fields, so a plan-loaded node
   reports `plan` for every field a code override does not outrank.
5. A skipped record carries no executed policy, and the reader does not invent
   one for it.

**The evidence** is `packages/flow/tests/test_run.py:210` —
`test_node_policy_records_values_and_sources`, which asserts a mixed
`node`/`code` source map (`retries` and `retry_delay_seconds` from `node`,
`timeout` from `code`) and then a plan-loaded node whose timeout reports `plan`;
`packages/flow/tests/test_plan_document.py:262` —
`test_plan_loaded_policy_and_override_precedence`, which asserts
`policy.source.retries == "plan"` after loading a plan;
`packages/flow/tests/test_acceptance.py:183`, which asserts
`policy.source.retries` is `node` on every retried simulate attempt; and
`packages/flow/tests/test_run.py:253` —
`test_dependencies_instances_and_skips_keep_identity`, whose skipped record
carries no `policy` (line 302).

**Where it fits.** The plan override that can outrank code policy is
(Set a flow's parameters outside the code) `CP-026`; the record that carries the
policy is (Audit a run) `CP-020`; the occurrence it applied to is
(Identify one occurrence among repeats) `CP-077`.

**Where it strains.** `source` names where a value came from, not whether the
caller intended that origin. A loaded plan supplies all three fields, so one
field changed in the plan document reports `plan` for all three; a code override
can then outrank individual fields.
