---
id: INFO-007
type: info
title: Install, run, and maintain
summary: Install, run, test, lint, and release steps for sequence_extensions, as present in the repo
date: 2026-11-13
status: current
---

# Install, run, and maintain

The product is six distributions with two console scripts, `flow-runner` and `seq-ext-gui` (`INFO-002`): no service to deploy. Day-to-day operation is install, run, test, lint, and release.

## Install

- `pip install sequence-extensions-flow` — the umbrella distribution from PyPI; add `[gui]` for the GUI
- `./setup.sh` — from a source checkout, creates `.venv` and installs all six packages editable plus the dev tools
- `pip install -e packages/ext -e packages/graph -e packages/flow -e packages/runner -e packages/gui -e packages/umbrella` — the manual equivalent
- Requires Python >= 3.11; the engine distributions have no runtime dependencies

## Run

- Use the Python API: `from sequence_extensions.flow import execute_flow, gather, node, RunOptions` — embedding a host application (`CP-027`)
- `execute_flow` writes its run log to `runs/<run_id>.jsonl` under the working directory (default); pass `RunOptions(log=...)` to choose the directory
- CPU-bound campaigns run on `ProcessGraphPool` (`CP-022`); build the fan-out in the root/parent body, because a process worker cannot submit or return a live future. Running at an HPC cluster follows the recipe pattern: `INFO-012`
- Run from a plan document, no driver script (`CP-026`): `flow-runner PLAN.json --module MODULE` (or `python -m sequence_extensions.flow_runner PLAN.json --module MODULE`)
  - The document carries root inputs, per-node parameters and policy, the edges, and run options; the module is named on the command line
  - Flow selection is external: `--flow NAME` picks the root (or the module's only node); the document never stores it
  - `--log DIR` chooses the log directory (also not stored); `--list` shows the nodes in the module without reading a plan
  - Exit codes: 0 ok, 1 flow failure, 2 usage or config error (bad JSON/schema, missing or unknown flow) — cron, CI, SLURM can branch on them (`CP-028`)
  - The plan names a module to import; treat it as trusted code

## Test and lint

- `pytest` — full workspace suite
- `pytest tests packages/ext/tests packages/graph/tests packages/flow/tests packages/runner/tests packages/umbrella/tests --cov --cov-report=term-missing` — engine suite with the 90% coverage floor
- `pytest packages/gui/tests` — GUI suite
- `ruff check packages tests` and `ruff format --check packages tests` — lint and format check
- `ruff check packages tests --fix` and `ruff format packages tests` — auto-fix
- Optional pre-commit hooks (`.pre-commit-config.yaml`): ruff, ruff-format, trailing-whitespace, end-of-file-fixer

## CI and release

- CI (`.github/workflows/tests.yml`) runs on push to `main` and on PRs: Python 3.11 and 3.12, install all six packages editable, engine and GUI pytest jobs, ruff check, ruff format check, then `for pkg in packages/*; do python -m build "$pkg"; done`
- No Makefile; release automation is the `wheels.yml` build/attach workflow
- The release workflow builds a wheel and sdist for every package into `dist/`, smoke-tests the wheels from `dist/` alone, stages the plan-schema artifact, and attaches them to the GitHub release for a `v*` tag
- Release is manual: bump the version in each owning `packages/*/pyproject.toml` and the matching `__version__` in `packages/umbrella` and `packages/gui`; the `v*` tag must match `sequence_extensions.__version__`. Record the change in `CHANGELOG.md` (Keep a Changelog, SemVer), merge after CI passes
- `CONTRIBUTING.md` defines the PR process: branch from `main`, tests and lint pass, CHANGELOG updated under Unreleased
