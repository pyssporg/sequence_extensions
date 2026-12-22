# IMP-057 — Pin cancellation scope, timing, and audit semantics

## Intent

Use one cancellation rule for every execution scope. Only blast radius differs. Futures owns exact step and evaluation cancellation; flow owns run acceptance, verdict, complete record, and rerun exclusion; GUI hard termination remains separate. The canonical policy lives under futures, and other packages reference it.

## Scope

Changes: one canonical futures cancellation policy, cancellation use cases, revised cross-layer decisions, futures and flow implementation, public references after implementation, and focused regression tests. Evaluation loses its pending-only exception. Flow removes occurrence-level cancellation fan-out after futures proves equivalent exact-scope cancellation. Same-graph rerun exclusion is included. GUI behavior and runner job control remain unchanged.

Deliberately unchanged: the six flow public names, `flow-plan/3`, schema-4 run-log records, cooperative versus hard-stop distinction, and host ownership of operating-system signals. Cancellation still does not wait for abandoned Python threads. No graceful-drain operation is added in this item.

## Steps

1. Owner (product/architecture), completed 2026-12-22: ratify the uniform policy in one futures architecture leaf and reference it from futures, flow, GUI, and umbrella documents. Revise `CP-093`, `CP-097`, `CP-089`, `CP-056`, `CP-020`, and `CP-087` so scope changes only blast radius. Revise `DR-023` and `DR-024` to assign exact active/pending execution cancellation to futures and run acceptance/audit to flow. Artifacts: canonical futures policy, six use cases, aligned architecture leaves, and archived decisions.
2. Owner (futures): implement one internal exact-execution cancellation path using each entry's raw outcome, generation, and execution. Make body entry and cancellation atomic with lifecycle delivery. Extend `Evaluation.cancel()` to pending and active entries without cancelling overlapping direct runs or other evaluations. Separate logical outcome delivery from physical claim release so claims remain until abandoned bodies exit. Preserve settled outcomes and process reaping; keep `pool.close()` as cancellation followed by executor wait. Artifacts: future/evaluation/execution internals and focused lifecycle, scope-isolation, process, callback, and cancellation tests.
3. Owner (flow): replace occurrence-level fan-out with the evaluation's uniform cancellation after futures tests pass. Retain pre-submit cancellation, run cancellation acceptance, one cancellation/completion winner, complete finalization, root-result success, and same-graph rerun exclusion. Artifacts: execution session/pass internals, closed-pool and cancellation-race tests, active-process and rerun tests.
4. Owner (documentation): align futures and flow public references plus remaining architecture and implementation leaves with the implemented promises. Remove pending-only evaluation and flow fan-out wording rather than adding parallel explanations. Artifacts: public references and current-state leaves.
5. Owner (verification): prove each regression test fails against the relevant old behavior, then run focused tests, package suites, workspace lint, and breakdown validation. Record residual platform, graceful-drain, or external-process limits in verification leaves. Artifacts: test results and updated verification leaves.

## Acceptance

- One policy applies to step, evaluation, and run scopes: no current execution is a harmless non-sticky no-op; start and cancellation have one atomic order; settled outcomes never rewind; repeated cancellation is harmless.
- Active Python becomes logically cancelled without preemption or waiting; retries stop, late settlement is discarded, and side effects may continue. Engine-started process children terminate and reap before cancellation returns.
- Evaluation cancellation covers its exact pending and active entries, including returned work, without cancelling overlapping direct executions or other evaluations. Logical cancellation never releases a step claim while its abandoned body still executes.
- Flow contains no occurrence-level cancellation fan-out. Run cancellation and completion have one winner; accepted cancellation skips pending work, stops retries, discards late results, leaves other runs intact, and returns a complete record.
- A successful run always has a resolved root result. Closed-pool or rootless completion without accepted cancellation reports an error.
- Same-graph rerun is rejected while abandoned attempts from an earlier cancelled run execute and becomes available after they exit. No public schema, graceful-drain, or GUI/runner behavior changes.

## Verification

Uniform-policy contract pass completed 2026-12-22: the canonical futures policy and all six cancellation use cases pass standalone authoring checks with zero findings; old CP-097 title/path references are gone; GUI validation is clean; umbrella, futures, and flow validation reports only pre-existing findings, including the `IMP-028` unresolved-reference HARD and the flow public-members line-cap HARD (70 lines, 72 in `HEAD`); `git diff --check` is clean. No runtime tests ran in this documentation-only pass. Steps 2–5 and implementation closure remain open.

- `pytest packages/futures/tests -q`
- `pytest packages/flow/tests/test_cancellation.py packages/flow/tests/test_persistent_futures.py packages/flow/tests/test_process_pool.py packages/flow/tests/test_finalize.py -q`
- `pytest packages/flow/tests packages/runner/tests packages/umbrella/tests -q`
- `pytest packages/gui/tests -q`
- `ruff check packages tests`
- `python3 /home/eriro/pwa/2_work/agent_methods_and_tools/src/agent_methods/methods/breakdown-folder/scripts/bdf check --root packages/umbrella/docs/breakdown --strict`
- `python3 /home/eriro/pwa/2_work/agent_methods_and_tools/src/agent_methods/methods/breakdown-folder/scripts/bdf check --root packages/futures/docs/breakdown --strict`
- `python3 /home/eriro/pwa/2_work/agent_methods_and_tools/src/agent_methods/methods/breakdown-folder/scripts/bdf check --root packages/flow/docs/breakdown --strict`
- `python3 /home/eriro/pwa/2_work/agent_methods_and_tools/src/agent_methods/methods/breakdown-folder/scripts/bdf check --root packages/gui/docs/breakdown --strict`
- `python3 /home/eriro/pwa/2_work/agent_methods_and_tools/src/agent_methods/methods/breakdown-folder/scripts/bdf node-size --root packages/umbrella/docs/breakdown --strict`
- `python3 /home/eriro/pwa/2_work/agent_methods_and_tools/src/agent_methods/methods/breakdown-folder/scripts/bdf node-size --root packages/futures/docs/breakdown --strict`
- `python3 /home/eriro/pwa/2_work/agent_methods_and_tools/src/agent_methods/methods/breakdown-folder/scripts/bdf node-size --root packages/flow/docs/breakdown --strict`
- `python3 /home/eriro/pwa/2_work/agent_methods_and_tools/src/agent_methods/methods/breakdown-folder/scripts/bdf node-size --root packages/gui/docs/breakdown --strict`
- `git diff --check`

## Stop condition

Stop and ask before adding sticky pre-cancellation, graceful drain, waiting for arbitrary Python threads, changing public schemas or the six-name flow surface, adding runner job control, changing GUI hard-stop semantics, or requiring a new public futures surface. If evaluation cancellation cannot isolate exact entries from overlapping direct runs, stop and revise the decision rather than cancelling through the latest public node state. A platform-specific process guarantee that cannot be proven remains recorded as a limit rather than claimed as portable.
