---
id: INFO-007
type: info
title: Install, run, and maintain
summary: Workspace install, run, test, lint, CI, and release steps; the plan CLI surface is the runner's and the test strategy is INFO-006
date: 2026-11-13
status: current
---

# Install, run, and maintain

## Purpose

The maintainer installing, running, or releasing the workspace uses this node for the cross-package routine steps; without it, install, lint, CI, and release have no stated workspace procedure.

---

The product is six distributions with two console scripts, `flow-runner` and `seq-ext-gui` (`INFO-002`): no service to deploy. Day-to-day operation is install, run, test, lint, and release.

## Install, run, and release

- `pip install sequence-extensions-flow` installs the umbrella distribution from PyPI; add the `[gui]` extra for the GUI.
- `setup.sh:1` creates `.venv` from a source checkout and installs all six packages editable plus the dev tools; the manual equivalent is `pip install -e packages/ext -e packages/futures -e packages/flow -e packages/runner -e packages/gui -e packages/umbrella`.
- Embed the engine with `from sequence_extensions.flow import FlowExecutor, gather, node`; `with FlowExecutor(log=...) as flow:` constructs and runs the graph, and a run writes its log under the `runs/` directory as `<run_id>.jsonl` unless `FlowExecutor(log=...)` chooses a directory.
- Run a plan document with `flow-runner PLAN.json --module MODULE`. Only `flow-plan/4` override-and-exploration input is accepted; its real root selects the flow and `--flow` must match when supplied. Display restore is unvalidated, while Resolve and Execute synchronize current code and explicit overrides before fresh work. Other markers fail as unsupported. The override/exploration and fresh-Execute boundary is `INFO-003`; detailed CLI behavior belongs to the runner package. Exit codes are 0 ok, 1 flow failure, and 2 usage or config error.
- `pytest` runs the full workspace suite; the engine and GUI coverage commands and the coverage floor are in `INFO-006`.
- `ruff check packages tests` and `ruff format --check packages tests` check lint and format; `--fix` and `ruff format packages tests` auto-fix them. Optional pre-commit hooks (`.pre-commit-config.yaml`) run ruff, ruff-format, trailing-whitespace, and end-of-file-fixer.
- CI (`.github/workflows/tests.yml:1`) runs on push to `main` and on PRs: Python 3.11 and 3.12, editable install of all six packages, engine and GUI pytest jobs, `ruff check`, `ruff format --check`, then a `python -m build` per package.
- The `wheels.yml` build/attach workflow builds a wheel and sdist for every package into `dist/`, smoke-tests the wheels from `dist/` alone, stages the plan-schema artifact, and attaches them to the GitHub release for a `v*` tag.
- Release is manual: bump each owning package's `pyproject.toml` version and the matching `__version__`, tag `v*` to match `sequence_extensions.__version__`, record the change in `CHANGELOG.md` (Keep a Changelog, SemVer), and merge after CI passes. `CONTRIBUTING.md` defines the PR process.
