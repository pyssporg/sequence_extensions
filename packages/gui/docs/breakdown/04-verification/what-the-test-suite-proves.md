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

- `test_static.py` checks local assets, safe DOM construction, JavaScript syntax, and lossless v4 plan/run helpers. Tagged 1.0, -0.0, and 9007199254740993 survive deep clones and exact display without JavaScript number coercion. Controller spies prove fresh `root_inputs`, latest-value restore, exact-identity override upserts with partial policies and duplicate occurrences, saved versus synchronized status, and edit races; completion applies post-execution `result.plan`, reveals root-only children, preserves surviving identity, marks inspection stale, and leaves history replay unchanged. Duplicate same-path/same-argument and out-of-order records map only by exact occurrence identity. Graph tests cover real root, returned relationships, and all inspection states; static checks reject synthetic roots and scoring heuristics.
- `test_engine.py` proves strict forged-cache display/export with zero bodies, cached metadata cannot decide editing or execution, explicit code-bound override failure, exact independent override identity despite equal values, nested/default propagation, root and child policy/auto synchronization, composite pending work versus required-leaf Resolve, and saved-versus-synchronized status. It also covers strict root-only restore, explicit unsupported-version rejection, lossless tagged numbers, reserved `plan` input, success/failure actual post-run structure, exception-carried partial failure plans, and additive result flags. `test_examples.py` proves fresh selection has no child effects, explicit root policy composes the sample, targeted real-root Resolve exposes `expand_branches`, child Resolve writes only permitted artifacts without a run log, and fresh execution preserves module-binding behavior. `test_schema.py` validates only current v4 and lossless worker fields (How a plan document is validated) `INFO-048`.
- `test_api.py` and `test_jobs.py` drive every endpoint, SSE replay, cancel, timeout, and crash path through a fake worker; `test_api.py` also rejects half-specified resolve targets.
- The fake worker keeps HTTP and job tests free of engine startup cost and flow behaviour, so a job bug shows without a real flow.
- API and worker CLI tests start the real worker, and the shipped-sample test runs the real engine.
- The plan-resolve-edit-execute walkthrough is a hand check, not an automated test (What is not verified) `TEST-004`.
- `pytest packages/gui/tests` collects 164 tests across the eight modules.
