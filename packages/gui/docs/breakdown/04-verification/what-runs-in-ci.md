---
id: TEST-003
type: test
title: What runs in CI
summary: One tests workflow, engine and GUI jobs, Python 3.11 and 3.12, split coverage
date: 2026-11-19
status: current
---

# What runs in CI

## Purpose

The reader checking continuous integration uses this leaf to see what jobs and Python versions run in CI; without it, a local green run can be mistaken for the gate.

---

One tests workflow runs two jobs — engine and GUI — on Python 3.11 and 3.12 from a single checkout.

- `.github/workflows/tests.yml:1` triggers on every push to `main` and every pull request.
- An engine job runs the engine and runner suites, and a GUI job runs `packages/gui/tests`.
- Both jobs matrix over 3.11 and 3.12, with fail-fast off so every combination finishes.
- Actions checks out the one repo; there is no sibling engine clone.
- Both jobs install all six packages editable, with pip caching.
- The engine job measures `sequence_extensions` and enforces the repo `fail_under = 90` gate.
- The GUI job measures `seq_ext_gui` with no `fail_under` gate.
- Ruff and pytest run per job (How the engine dependency is wired) `INFO-041`.
