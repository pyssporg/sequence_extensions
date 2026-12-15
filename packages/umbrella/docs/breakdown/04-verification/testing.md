---
id: INFO-006
type: info
title: Test strategy
summary: How the workspace suite is run and trusted — workspace config, coverage floor, level markers, the e2e reference gate, and claim verification; per-area detail lives in each package
date: 2026-11-13
status: current
---

# Test strategy

## Purpose

The maintainer changing a test, a marker, or the coverage floor uses this node to see the workspace test strategy and where each claim is verified; without it, the per-package suites share no stated contract and the e2e gate's rules are invisible.

---

The suite is pytest (>= 8, < 9) with pytest-cov. `pytest` runs the whole workspace: the root `pyproject.toml` sets `pythonpath` and `testpaths` across the root and every `packages/*`, and `xfail_strict = true` makes a passing xfail a failure. The coverage floor is 90% (`fail_under = 90`).

## Run

- `pytest` runs the full workspace suite.
- `pytest tests packages/ext/tests packages/futures/tests packages/flow/tests packages/runner/tests packages/umbrella/tests --cov --cov-report=term-missing` runs the engine suite with the coverage floor.
- `pytest packages/gui/tests --cov=seq_ext_gui --cov-report=term-missing` runs the GUI suite.
- `UPDATE_REF=1 pytest packages/flow/tests/e2e` regenerates the e2e reference after intended changes only; regeneration skips rather than passes, so it cannot self-approve.
- CI runs the same suite with coverage on Python 3.11 and 3.12 (`INFO-007`).

Every test carries exactly one level marker (`level_unit`, `level_component`, `level_integration`, `level_system`); the timing-sensitive set carries `flaky_timing` and is excluded from the default gate. Tests are grouped by package with fixtures beside the tests that use them. The root `conftest.py` owns the level markers and the shared options fixture, and the flow tests conftest runs the e2e fixture guard. Root `tests/` keeps only the workspace marker policy.

The per-area test map and the current counts and coverage live with each package's verification layer and breakdown README; this node owns the workspace strategy, not a snapshot of the tree.

Claim verification rests on four rules. Vision claims (`INFO-001`) verify by test: parallelism by an in-flight counter, audit by node-record assertions, and retry by attempt counts. Use cases (`INFO-010`) each cite their evidence file. Stress-hardening findings (`INFO-014`) each cite a regression test. The e2e harness commits its reference under `packages/flow/tests/e2e/ref`, pins the run id and clock per root node, keeps its scratch git-ignored, and matches a fresh fixed-clock run byte for byte; its oracle imports nothing from the package and checks the log's sequence, record kinds, and artifact bytes, with `RunLog.diff` kept as a second, weaker gate.
