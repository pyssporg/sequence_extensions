---
id: TEST-005
type: test
title: How the flow suite is organised
summary: The flow test-suite map from public surface and graph execution to process, planning, cancellation, examples, and e2e golden
date: 2026-12-10
status: current
---

# How the flow suite is organised

## Purpose

The engineer judging a flow change uses this node to see which test file proves which concern; without it, a green suite is mistaken for evidence that the changed behaviour is covered.

---

The package suite is `packages/flow/tests/`. The current snapshot is **236
tests** (230 outside the 6 example tests in `test_examples.py`); refresh the
number with `pytest packages/flow --collect-only -q` in the workspace
virtualenv. The committed e2e golden fixture guard is active.


- `test_exports.py` pins the seven-name public surface and the removed old names, and proves `RunLog` has no comparison member.
- `test_node.py` proves decoration, inline execution, retry, timeout, submit semantics, blocking/iteration guards, plain-future return and dependency, metadata, and pickling.
- `test_run.py` proves run identity, log records, drain, failures and skipped records, policy values/sources, owned/caller pools, concurrency bounds, fixed-clock reference mode, provisional clearing, and fixed-path exclusivity.
- `test_nested.py` proves nesting, gather shapes, returned containers of nodes, composite failure/timeout, pending-subtree drain, and fixed-clock determinism.
- `test_options.py` proves `FlowExecutor` keywords, defaults, validation, and disabled logging.
- `test_runlog.py` proves serialization policy, writer thread safety, schema 3, abandon, and reference mode.
- `test_runlog_tools.py` proves reading-toolkit selection, summarize, and real-run logs.
- `test_process_pool.py` proves process-backed attempts, one child per attempt, retry records, dependency skips, direct call in child, timeout child kill, crash handling, and process-worker submit rejection.
- `test_process_failure.py` proves worker death, unpicklable exception transport, child kill, parent-written timeout record, and complete `run_end`.
- `test_acceptance.py` proves the benchmark campaign end to end.
- `test_hardening.py` proves serialization corner cases, iterative retries, strict JSON, fire-and-forget `failed_nodes`, gather mapping/tuple shapes, unbound future failure, and the generic guard hook.
- `test_settle.py` proves returned-future settlement, drain of fast/slow/fire-and-forget work, retried attempt records, and graph records matching the file.
- `test_cancellation.py` proves cooperative cancellation before/during a run, no raise, complete cancelled log, per-run isolation, and post-timeout reuse.
- `test_position.py` proves root-versus-wrapped position independence.
- `test_graph.py` proves `FlowGraph`/`FlowNode` public members (`find`, `params`, `children`, `partial`, `blocked`, `result`), container reference resolution, override target forms and invalidation, and plan read-only refusals.
- `test_plan_document.py` proves `flow-plan/3` export scope, values/read-only reasons, deterministic plain JSON, plan round-trip/path decode, unknown input/node/setting rejection, identity override/read-only refusal, overrides/reset, policy precedence, auto_resolve export/load, and root overrides.
- `test_plan_binding.py` proves plan input binding (positional, keyword-only, defaults, reserved `plan` name), unknown node-parameter rejection, and reachable node-function discovery.
- `test_plan_validation.py` proves strict `flow-plan/3` validation refusals, document loading, and value decoding.
- `test_pickle_transport.py` proves the node-function pickle alias registration and import failure paths.
- `test_plan_schema.py` proves draft 2020-12 validation, rejection cases, unknown-edge rejection, and checked-in artifact drift.
- `test_examples.py` proves the `campaign`, `policies`, `run_log`, `plan_workflow`, `process_nodes`, and `cancel` examples.
- `packages/flow/tests/e2e/test_flows.py` proves the committed reference logs and artifacts, determinism, and the separate regeneration phase.
- `packages/flow/tests/e2e/test_policy.py` proves the golden carries provenance and cannot be rewritten silently.

INFO-014 owns stress-hardening findings; workspace marker policy lives at root tests, not in this package.
