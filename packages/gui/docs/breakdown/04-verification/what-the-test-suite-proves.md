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

- `test_static.py` checks every asset exists, stays local, avoids `innerHTML`, parses with `node --check`, and lays out empty, sparse, and aliased graphs.
- `test_engine.py` plans the fixture flow and executes it; `test_examples.py` plans, runs, and re-plans the shipped `imaginary_flow` sample after changing `simulations` and exercises its `inspect_cli.py` selective-resolution and argument-override facts; `test_schema.py` rejects a wrong schema const, missing keys, unknown node keys, and out-of-range retries, and checks the form metadata derived from the published artifact (How a plan document is validated) `INFO-048`.
- `test_api.py` and `test_jobs.py` drive every endpoint, SSE replay, cancel, timeout, and crash path through a fake worker.
- The fake worker keeps HTTP and job tests free of engine startup cost and flow behaviour, so a job bug shows without a real flow.
- API and worker CLI tests start the real worker, and the shipped-sample test runs the real engine.
- The evaluate-edit-execute walkthrough is a hand check, not an automated test (What is not verified) `TEST-004`.
- `pytest packages/gui/tests` collects 117 tests across the eight modules.
