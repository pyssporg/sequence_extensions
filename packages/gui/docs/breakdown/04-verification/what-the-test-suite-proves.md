---
id: TEST-001
type: test
title: What the test suite proves
summary: Static, engine, schema, API, integration, and browser checks
date: 2026-11-13
status: current
---

# What the test suite proves

The suite proves the static assets, engine adapter, plan validation, API, job lifecycle, and real-worker path; it cannot prove the browser runs them together.

- **Static assets:** `test_static.py` checks every asset exists, stays local, avoids `innerHTML`, parses with `node --check`, and lays out empty, sparse, and aliased graphs.
- **Engine and schema:** `test_engine.py` plans the fixture flow and executes it; `test_examples.py` plans the shipped `imaginary_flow` sample; `test_schema.py` rejects a wrong schema const, missing keys, unknown node keys, and out-of-range retries, and checks the form metadata derived from the published artifact (`INFO-048`).
- **API and jobs:** `test_api.py` and `test_jobs.py` drive every endpoint, SSE replay, cancel, timeout, and crash path through a fake worker.
- **Fake isolation:** the fake worker keeps HTTP and job tests free of engine startup cost and flow behaviour, so a job bug shows without a real flow.
- **Integration:** API and worker CLI tests start the real worker; the shipped-sample test runs the real engine.
- **Manual browser:** the evaluate-edit-execute walkthrough is a hand check, not an automated test (`TEST-004`).
- **Count:** `pytest packages/gui/tests` collects 109 tests across the eight modules.
