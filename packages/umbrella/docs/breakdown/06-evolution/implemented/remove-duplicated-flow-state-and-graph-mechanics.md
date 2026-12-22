---
id: IMP-056
type: imp
title: Remove duplicated flow state and graph mechanics
summary: Flow now projects futures-owned runtime state for audit, with bounded flow-owned construction, plan, policy, and record state
date: 2026-12-22
status: implemented
---

# Remove duplicated flow state and graph mechanics

## Purpose

The maintainer auditing duplicate-state removal uses this item to see the implemented boundary, verification, and residual limits; without it, closure evidence and remaining flow-owned state are scattered.

---

**Before.** Flow duplicated futures-owned outcomes, returned-work edges, graph traversal, raw arguments, attempt rules, and execution bookkeeping. The cleanup needed to remove those second sources of truth without deleting flow's plan, audit, identity, and process envelope.

**Result.** Futures owns runtime outcomes and origins, returned edges, graph shape, raw arguments, attempt rules and execution. `GraphNodes` is the single transient flow audit projection; `Finalize` handles records, verdict, and process replay from futures-reported causes rather than duplicate cause walks. Ordinary runtime graph reads use `GraphShape`; finalization uses an identity-seen public-state fallback only for already-recorded cycles. Bare containers remain opaque.

Construction-only `_construct_return_refs` remains flow-owned because raw direct expansion executes no futures evaluation. Raw expansion preserves pending handles and exact `BaseException` propagation; graph invalidation clears the map. Bounded cleanup reuses public `describe_parameters`/`arguments` and `AttemptPolicy` defaults/validation while retaining resolved invocation propagation, sparse policy layers and provenance, schema mapping, and `save_payloads`. Pending record ordinals come from callbacks; in-body parent identity and returned-work aggregate duration remain flow-owned. The 12-file flow-source diff adds 168 and deletes 355 lines: net -187.

**Verification.** Ownership tests failed before implementation: four outcome/returned-work, six parameter/policy, and one attempt-ordinal test, with the companion parent-identity control passing. Independent review proved five more regressions red before fixes: two cycle/dependents, two pending-input/`BaseException`, and one stale construction snapshot after invalidation. All five review reproductions now pass.

Final engine command `pytest tests packages/ext/tests packages/futures/tests packages/flow/tests packages/runner/tests packages/umbrella/tests --cov --cov-report=term-missing` passed 690 tests with 94.30% coverage. Flow passed 335 tests; GUI passed 144 with one existing StarletteDeprecationWarning. Ruff passed, five focused cancellation/process repetitions each passed 41 tests, and `git diff --check` was clean.

**Residual limits.** Verification was Linux only; non-Linux process behavior remains unverified. No futures public API, plan or run-log schema, six-name flow surface, cancellation contract, or GUI behavior changed.
