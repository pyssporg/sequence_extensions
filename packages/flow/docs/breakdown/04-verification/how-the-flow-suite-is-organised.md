---
id: TEST-005
type: test
title: How the flow suite is organised
summary: The flow test-suite map from public surface and graph execution to process, planning, cancellation, examples, and e2e golden
date: 2026-12-22
status: current
---

# How the flow suite is organised

## Purpose

The engineer judging a flow change uses this node to see which test file proves which concern;
without it, a green suite is mistaken for evidence that the changed behaviour is covered.

---

The package suite is `packages/flow/tests/`. The current snapshot is **335 tests** (311 outside
the 24 example tests in `test_examples.py`); refresh the number with
`pytest packages/flow --collect-only -q` in the workspace virtualenv. The committed e2e golden
fixture guard is active.

- `test_exports.py` pins the six-name public surface (`node`, `gather`, `FlowGraph`, `FlowExecutor`, `Run`, `RunLog`), the removed old names including `FlowNode`, and that `RunLog` has no comparison member.
- `test_node.py` proves decoration, lazy `RecursiveFuture` handle calls, run-time policy execution, retry, timeout, blocking/iteration guards, plain-future return and dependency, metadata, and pickling.
- `test_lazy_graph.py` proves lazy calls return fresh detached future handles, root-only versus expanded `construct` by `auto_resolve`, `resolve` expanding/materializing children and returning snapshot values one level at a time, and lazy `run` including gather and process paths.
- `test_run.py` proves run identity, log records, failures and skipped records, policy values/sources, owned/caller pools, concurrency bounds, fixed-clock reference mode, clearing of inspection state and recomputation, fixed-path exclusivity, resolved-`None` success, closed-pool or other rootless completion errors, and complete records plus verdict for an already-recorded returned-work cycle.
- `test_nested.py` proves nesting, gather shapes, returned node handles via explicit `unpack` (bare containers stay opaque), composite failure, per-node attempt timeout, and fixed-clock determinism.
- `test_options.py` proves `FlowExecutor` keywords, defaults, validation, and disabled logging.
- `test_runlog.py` proves serialization policy, writer thread safety, schema 4, abandon, and reference mode.
- `test_runlog_tools.py` proves reading-toolkit selection, summarize, and real-run logs.
- `test_process_pool.py` proves process-backed attempts, one child per attempt, retry records, dependency skips, plain helper call in child, timeout child kill, active-cancellation child kill with a complete stable log, crash handling, process-worker node-call rejection, and single-root dispatch-failure logging.
- `test_process_failure.py` proves worker death, unpicklable exception transport, child kill, parent-written timeout record, and complete `run_end`.
- `test_acceptance.py` proves the benchmark campaign end to end.
- `test_hardening.py` proves serialization corner cases, iterative retries, strict JSON, returned-failure `failed_nodes`, gather mapping/tuple shapes, unbound future failure, and the generic guard hook.
- `test_settle.py` proves returned-work resolution through graph futures outcomes (`GraphNodes.outcome`), dropped-handle non-execution, gathered-work logging, retried attempt records, graph records matching the file, and per-node attempt timeout settlement.
- `test_finalize.py` proves pending-attempt finalization, cause resolution from futures outcomes for occurrence/gather dependencies, returned-work logging, child-record replay, and absence of a duplicate final-error cache.
- `test_attempt_record_ownership.py` proves callback-owned ordinals for pending records and flow-owned parent identity plus returned-work aggregate duration across a retry.
- `test_cancellation.py` proves pre-submit acceptance without submission, stop-during-submit handoff, prompt active cancellation through one owned `Evaluation.cancel()` with no occurrence fan-out, cancellation/completion ordering in both directions, no late verdict rewind, stopped retries, same-graph exclusion through finalization for every verdict and until abandoned Python exits, reentrant rejection without deadlock, separate-graph concurrency, preservation of finalize and dispatch errors, complete cancelled logs, post-timeout reuse, and failure-origin lookup through cancelled intermediates.
- `test_persistent_futures.py` proves one persistent `RecursiveFuture` per occurrence with no flow rebuild across resolve/run, policy override, process mode, gather futures, and outcome clearing between runs.

Planning, pickling, graph-member, example, and e2e test files are (Planning and e2e test map) `TEST-006`.
`INFO-014` owns stress-hardening findings; workspace marker policy lives at root tests, not in this package.
