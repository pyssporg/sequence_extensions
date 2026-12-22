---
id: TEST-001
type: test
title: What the test suite proves
summary: Static, engine, schema, API, integration, and browser checks
date: 2026-11-13
status: current
---

# What the test suite proves

## Purpose

The reader relying on the test suite uses this leaf to see what the tests prove and what they cannot; without it, green tests read as browser coverage.

---

The suite proves the static assets, engine adapter, plan validation, API, job lifecycle, and real-worker path; it cannot prove the browser runs them together.

- `test_static.py` checks local assets, safe DOM construction, JavaScript syntax, and pure plan/run helpers. Controller request spies prove root selection and single-node auto-selection evaluate automatically with zero resolve or execute requests, graph selection has zero requests, root edits debounce to one latest-value evaluation, and imports evaluate without losing values. Busy parameter, policy, and `auto_resolve` edits survive and reconcile, and Resolve updates the same plan and inspection overlay. Transitive downstream invalidation hides stale values while preserving unrelated resolved values. Imported value 9 survives overlapping discovery and import before file selection. Graph helpers cover provisional resolved, unresolved, resolving, and stale states. Other checks cover required inputs, root recovery, the GUI-only synthetic root, and graph layouts.
- `test_engine.py` plans, resolves, and executes the fixture flow, checks pure engine plans without GUI annotations, proves a root-only seed uses one `run_flow` construction while node edits and stale identities retain their behavior and warnings direct the user to current occurrences after automatic synchronization, and checks deep-copy `to_engine_plan()`, `ResolveTarget` validation, mode-specific result classes, and `auto_resolve` round-trips; `test_examples.py` proves automatic selection planning composes the sample root without child artifacts, provisional values, or a run log, and plans, resolves, runs, and re-plans the shipped `imaginary_flow` sample after changing `simulations`. Its real-worker GUI integration test plans `inspect_pipeline`, resolves `expand_branches` to 7 nodes, edits `simulate` #1 `gain` to 0.5, resolves `simulate` #1, and checks provisional snapshots, model gain 0.5 in the `simulation_0` output, no `simulation_1` output, and no `_out/runs` log. `test_schema.py` rejects a wrong schema const, missing keys, unknown node keys, and out-of-range retries, and checks the form metadata derived from the published artifact (How a plan document is validated) `INFO-048`.
- `test_api.py` and `test_jobs.py` drive every endpoint, SSE replay, cancel, timeout, and crash path through a fake worker; `test_api.py` also rejects half-specified resolve targets.
- The fake worker keeps HTTP and job tests free of engine startup cost and flow behaviour, so a job bug shows without a real flow.
- API and worker CLI tests start the real worker, and the shipped-sample test runs the real engine.
- The plan-resolve-edit-execute walkthrough is a hand check, not an automated test (What is not verified) `TEST-004`.
- `pytest packages/gui/tests` collects 162 tests across the eight modules.
