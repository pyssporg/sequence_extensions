---
id: TEST-005
type: test
title: How the flow suite is organised
summary: The flow test-suite map and its 505-test, 94.59%-coverage snapshot, from exports and execution to process, planning, examples, and e2e
date: 2026-12-10
status: current
---

# How the flow suite is organised

## Purpose

The engineer judging a flow change uses this node to see which test file proves which concern; without it, a green suite is mistaken for evidence that the changed behaviour is covered.

---

The package suite is `packages/flow/tests/`; the engine suite snapshot is 505 tests at 94.59% coverage. That snapshot is stated once here, and the umbrella testing record points back to this node for it.

- `test_exports.py` pins the public `flow` surface.
- `test_node.py` proves decoration, inline execution, retry, backoff, timeout, submit semantics, worker fan-out, the blocking guard, plain-future return and dependency, policy validation, argument-name collisions, and node defaults.
- `test_run.py` proves run identity, drain, failure handling, skipped records, a caller-owned pool, concurrent runs, run-level retries, run timeout, and fixed ids.
- `test_nested.py` proves nesting, future-first fan-out, gather shapes (dict, nested, tuple, set, namedtuple), composite retry, timeout, and failure, pending-subtree drain, and fixed-clock determinism.
- `test_options.py` proves `RunOptions` and `NodePolicy` validation and resolution, including `node_policies` precedence.
- `test_runlog.py` proves serialization policy, writer thread safety, schema 2, abandon, reference mode, and reserved fields.
- `test_runlog_tools.py` proves reading-toolkit selection, the compact account, and two-run determinism.
- `test_process_pool.py` proves process dispatch, record replay, skip and dispatch-failure records, timeout transport, exit cancellation, worker restrictions, gather pickling, and CPU-bound wall gain.
- `test_acceptance.py` proves the benchmark campaign end to end.
- `test_hardening.py` proves the stress regressions: hang-free settlement, iterative retries, unique process aliases, `BaseException` settlement, hash-seed-stable logs, diff occurrence counting, strict JSON, `failed_nodes`, cross-pool rejection, ordered `intersect` and `union`, key collisions, and mapping gather.
- `test_settle.py` proves deferred-outcome drain, fast, slow, and late nodes, and deferred retry attempts.
- `test_process_failure.py` proves worker exit, an unpicklable payload, submit failure, a cancelled worker future, and timeout-versus-process behaviour.
- `test_cancellation.py` proves submit after abandon, cancel before attempt, abandoned parent settlement, and cancelled-run submit.
- `test_position.py` proves root-versus-wrapped position independence.
- `test_plan_document.py` proves the `flow-plan/2` shape, parameter, policy, and option overrides, the `execute_plan` round-trip, Path decoding, a missing root, policy precedence, and `plan_manifest`.
- `test_plan_schema.py` proves draft 2020-12 validation, rejection cases, and checked-in artifact drift.
- `test_examples.py` proves the `campaign`, `policies`, `run_log`, `plan_workflow`, and `process_pool` examples, plus committed plan and log artifacts matching a fresh fixed-clock run.
- `e2e/test_flows.py` proves version comparison against the committed reference, byte-for-byte artifacts, and the separate regeneration phase.
- `e2e/test_policy.py` proves the golden carries provenance and cannot be rewritten silently.

INFO-014 owns the stress-hardening findings and their regression evidence; `test_markers.py` and the umbrella contract smoke live at the workspace level, not in this package.
