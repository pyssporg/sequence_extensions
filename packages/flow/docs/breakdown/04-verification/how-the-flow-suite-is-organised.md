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

The engineer judging a flow change uses this node to see which test file proves which concern;
without it, a green suite is mistaken for evidence that the changed behaviour is covered.

---

The package suite is `packages/flow/tests/`. The current snapshot is **306 tests** (282 outside
the 24 example tests in `test_examples.py`); refresh the number with
`pytest packages/flow --collect-only -q` in the workspace virtualenv. The committed e2e golden
fixture guard is active.

- `test_exports.py` pins the seven-name public surface and the removed old names, and proves `RunLog` has no comparison member.
- `test_node.py` proves decoration, lazy handle calls, run-time policy execution, retry, timeout, submit semantics, blocking/iteration guards, plain-future return and dependency, metadata, and pickling.
- `test_lazy_graph.py` proves lazy calls return fresh detached handles, root-only versus expanded `construct` by `auto_resolve`, `resolve` expanding/materializing children and settling returned handles one level at a time, and lazy `run` including gather and process paths.
- `test_run.py` proves run identity, log records, drain, failures and skipped records, policy values/sources, owned/caller pools, concurrency bounds, fixed-clock reference mode, provisional clearing, and fixed-path exclusivity.
- `test_nested.py` proves nesting, gather shapes, returned containers of nodes, composite failure/timeout, pending-subtree drain, and fixed-clock determinism.
- `test_options.py` proves `FlowExecutor` keywords, defaults, validation, and disabled logging.
- `test_runlog.py` proves serialization policy, writer thread safety, schema 4, abandon, and reference mode.
- `test_runlog_tools.py` proves reading-toolkit selection, summarize, and real-run logs.
- `test_process_pool.py` proves process-backed attempts, one child per attempt, retry records, dependency skips, plain helper call in child, timeout child kill, crash handling, and process-worker node-call/submit rejection.
- `test_process_failure.py` proves worker death, unpicklable exception transport, child kill, parent-written timeout record, and complete `run_end`.
- `test_acceptance.py` proves the benchmark campaign end to end.
- `test_hardening.py` proves serialization corner cases, iterative retries, strict JSON, fire-and-forget `failed_nodes`, gather mapping/tuple shapes, unbound future failure, and the generic guard hook.
- `test_settle.py` proves returned-work resolution through the pool completion, drain of fast/slow/fire-and-forget work, retried attempt records, graph records matching the file, dispatch-failure settlement, and returned-timeout settlement.
- `test_finalize.py` proves pending-attempt finalization, completion-future cause resolution for FlowNode/gather dependencies, and child-record replay.
- `test_cancellation.py` proves cooperative cancellation before/during a run, cancellation wakeup from the completion condition wait, no raise, complete cancelled log, per-run isolation, post-timeout reuse, and failure-origin lookup through cancelled intermediates.
- `test_bridge.py` proves the flow-private completion tracker/bridge: version notifications, lost-wakeup-free waits, idempotent submission, public `Evaluation` mirroring, dispatch-failure settlement, and cancellation.
- `test_position.py` proves root-versus-wrapped position independence.

Planning, pickling, graph-member, example, and e2e test files are (Planning and e2e test map) `TEST-006`.
`INFO-014` owns stress-hardening findings; workspace marker policy lives at root tests, not in this package.
