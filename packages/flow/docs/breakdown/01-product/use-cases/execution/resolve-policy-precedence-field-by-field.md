---
id: CP-084
type: capability
title: Resolve policy precedence field by field
summary: Code override outranks plan policy, then node keywords, then built-in defaults field by field, and a loaded plan supplies all three fields
date: 2026-12-15
status: current
---

# Resolve policy precedence field by field

## Purpose

The engineer overriding policy for one attempt uses this capability to know the precedence order field by field and why a plan supplies all three fields; without it, a code or plan override is read as the wrong source.

---

Policy precedence is field by field: an explicit code override outranks plan
policy, which outranks an `@node` keyword, which outranks the built-in default,
and a loaded plan supplies a concrete value for all three fields.

**The request** is "which layer won for each policy field on this attempt?"

**The goal** is to know why each effective policy field has the value and source
it has when code and a plan both describe the same step.

**The observable outcome** is that one attempt can mix `node` and `code`
sources, and a plan-loaded node reports `plan` for every field a code override
does not outrank.

1. Precedence is explicit code override over plan policy over explicit `@node`
   keyword over the built-in default; a code override is field-level, and below
   it `@node` keywords resolve field by field, so one attempt can mix sources.
2. A plan carries a concrete value for all three fields, so a plan-loaded node
   reports `plan` for every field a code override does not outrank.

**The evidence** is `packages/flow/tests/test_run.py:210` —
`test_node_policy_records_values_and_sources`, where a plan-loaded node's
timeout reports `plan`; `packages/flow/tests/test_plan_document.py:262` —
`test_plan_loaded_policy_and_override_precedence`, which asserts
`policy.source.retries == "plan"` after loading a plan.

**Where it fits.** The record that shows the effective policy and source is
(See the policy an attempt actually used) `CP-078`; the plan override that
outranks code policy is (Set a flow's parameters outside the code) `CP-026`.

**Where it strains.** A loaded plan supplies all three fields, so one field
changed in the plan document reports `plan` for all three; a code override can
then outrank individual fields.
