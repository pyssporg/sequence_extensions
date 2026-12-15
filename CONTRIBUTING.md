# Contributing to sequence_extensions

Thanks for your interest in contributing! This document covers the basics of
setting up a development environment, running tests and lint, and opening a
pull request.

## Development setup

1. Clone the repository and enter the project directory.
2. Create a virtual environment (Python 3.11+):

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   ```

3. Install the workspace packages in editable mode with dev and GUI
   dependencies:

   ```bash
   ./setup.sh
   ```

   Or do it by hand:

   ```bash
   pip install pytest "pytest-cov>=5,<7" "ruff>=0.16.10,<0.17" \
     "jsonschema>=4.21,<5" "httpx>=0.27,<1"
   pip install -e packages/ext -e packages/futures -e packages/flow \
     -e packages/runner -e packages/gui -e packages/umbrella
   ```

   There is no root project: `pyproject.toml` at the repo root is workspace
   tooling only (pytest/ruff/coverage), and each distribution lives under
   `packages/` (`ext`, `futures`, `flow`, `runner`, `gui`, `umbrella`).

4. (Optional) Install the pre-commit hooks:

   ```bash
   pip install pre-commit
   pre-commit install
   ```

## Running tests

```bash
pytest
```

Bare `pytest` works because `pythonpath` and `testpaths` are configured in
`pyproject.toml`. It runs the workspace suite: root `tests/` (workspace marker
policy) plus `packages/{ext,futures,flow,runner,gui,umbrella}/tests/`.
Run engine tests with coverage (the engine enforces a 90% coverage floor):

```bash
pytest tests packages/ext/tests packages/futures/tests packages/flow/tests packages/runner/tests \
  packages/umbrella/tests --cov --cov-report=term-missing
```

GUI coverage is reported separately and is not gated:

```bash
pytest packages/gui/tests --cov=seq_ext_gui --cov-report=term-missing
```

For an HTML coverage report:

```bash
pytest --cov --cov-report html
```

## Running lint and format

```bash
ruff check packages tests
ruff format --check packages tests
```

To auto-fix lint issues and format your changes:

```bash
ruff check packages tests --fix
ruff format packages tests
```

## Pull request process

1. Create a feature branch from `main` (`git checkout -b my-feature`).
2. Make your changes, keeping the scope focused.
3. Add or update tests for your changes; all tests must pass.
4. Run `ruff check packages tests` and
   `ruff format --check packages tests` and fix any issues.
5. Update `CHANGELOG.md` under the "Unreleased" section (or the next version
   entry) describing your change.
6. Commit your changes with a clear, descriptive message.
7. Push the branch and open a pull request against `main`.
8. Ensure the CI checks (tests, coverage, lint, format, build) pass on your PR.

## Reporting issues

Please report bugs and request features via the
[issue tracker](https://github.com/pyssporg/sequence_extensions/issues).
