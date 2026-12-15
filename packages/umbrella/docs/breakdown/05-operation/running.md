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
- `./setup.sh` creates `.venv` from a source checkout and installs all six packages editable plus the dev tools; the manual equivalent is `pip install -e packages/ext -e packages/futures -e packages/flow -e packages/runner -e packages/gui -e packages/umbrella`.
- Embed the engine with `from sequence_extensions.flow import FlowExecutor, gather, node` (`CP-027`); `with FlowExecutor(log=...) as flow:` constructs and runs the graph, and a run writes `runs/<run_id>.jsonl` under the working directory unless `FlowExecutor(log=...)` chooses a directory.
- Run a plan document with `flow-runner PLAN.json --module MODULE` (`CP-026`). The document is a `flow-plan/3` graph document carrying root inputs, per-node parameters and policy, `auto_resolve`, and edges, with no executor setting; the module, root flow, and log directory are named on the command line. Exit codes are 0 ok, 1 flow failure, and 2 usage or config error. The CLI surface is the runner's (`INFO-012`) and the plan schema is the engine's (`INFO-049`).
- `pytest` runs the full workspace suite; the engine and GUI coverage commands and the coverage floor are in `INFO-006`.
- `ruff check packages tests` and `ruff format --check packages tests` check lint and format; `--fix` and `ruff format packages tests` auto-fix them. Optional pre-commit hooks (`.pre-commit-config.yaml`) run ruff, ruff-format, trailing-whitespace, and end-of-file-fixer.
- CI (`.github/workflows/tests.yml`) runs on push to `main` and on PRs: Python 3.11 and 3.12, editable install of all six packages, engine and GUI pytest jobs, `ruff check`, `ruff format --check`, then a `python -m build` per package.
- The `wheels.yml` build/attach workflow builds a wheel and sdist for every package into `dist/`, smoke-tests the wheels from `dist/` alone, stages the plan-schema artifact, and attaches them to the GitHub release for a `v*` tag.
- Release is manual: bump each owning `packages/*/pyproject.toml` version and the matching `__version__`, tag `v*` to match `sequence_extensions.__version__`, record the change in `CHANGELOG.md` (Keep a Changelog, SemVer), and merge after CI passes. `CONTRIBUTING.md` defines the PR process.
