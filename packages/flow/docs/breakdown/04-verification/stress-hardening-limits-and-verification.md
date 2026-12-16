---
id: INFO-060
type: info
title: Stress-hardening limits and verification
summary: Inherent limits of the hardening record, its named regression suites, and the owning and excluded leaves
date: 2026-12-15
status: current
---

# Stress-hardening limits and verification

## Purpose

The engineer reading the hardening record uses this node to see its inherent limits, regression verification, and ownership boundaries; without it, a documented limit is mistaken for an open defect.

---

Most regression probes live in `packages/flow/tests/test_hardening.py:21`; the O2
and O8 probes are recorded in `packages/runner/tests/test_runner.py:345` and `:386`. Every item
is fixed or documented; every fix has a named regression test. The release
decision is recorded in the product-wide decision archive.

- O6 is inherent: the engine cannot see which thread created another.
- O9 is field-selection semantics; it is documented, not changed.
- The fixed-clock cross-process lock uses POSIX `flock`; Windows keeps the
  in-process lock.
- A thread a node body starts does not inherit the run `ContextVar`.

- The suite map and current snapshot are owned by (How the flow suite is organised) `TEST-005`.
- `pytest packages/flow/tests/test_hardening.py` - 38 regressions; `pytest packages/runner/tests/test_runner.py` - the O2/O8 regressions.
- `ruff check packages tests` - clean.
- `UPDATE_REF=1 pytest packages/flow/tests/e2e` - reference logs regenerated for D1/D5.

The stress-hardening finding list, dispositions, and regression evidence are
owned by (Stress-hardening findings and dispositions) `INFO-014`. This node
excludes engine semantics at (Flow engine — graph value, executor service, and
the run log) `INFO-011`, the product-wide test strategy, and the release
decision record.
