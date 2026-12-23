# runner — reference

`sequence-extensions-runner` is the public headless run API
(`sequence_extensions.flow_runner.headless`) and the `flow-runner` command over
the [flow engine](/packages/flow/docs/reference.md). The runnable setup is
[`packages/runner/examples/flow_runner/`](/packages/runner/examples/flow_runner/);
shell, CI, HPC, and embedding recipes are in
[`hpc-recipes.md`](/packages/runner/docs/hpc-recipes.md); scope is owned by the
[runner breakdown](/packages/runner/docs/breakdown/README.md).

## API reference

### `flow-runner` — run a plan from the command line

```text
flow-runner PLAN.json --module MODULE [--flow NAME] [--log DIR]
flow-runner --module MODULE --list
python -m sequence_extensions.flow_runner plan.json --module mypackage.flows
```

`PLAN` is optional so `--list` works without one; `-` reads the plan from stdin. `--module` is a dotted module name, imported like any other. A v4 document's real `root.name` selects the flow; `--flow` is optional and must match it. `--log DIR` sets the run-log directory; executor settings never live in the document.

The runner accepts only `schema == "flow-plan/4"`; invalid JSON, a non-object, or another schema exits 2 with an unsupported-schema diagnostic. V4 display restore is unvalidated and invokes no node body. Execute synchronizes current code and explicit overrides, then delegates to `FlowExecutor.run` for fresh recomposition and a complete current run log. The CLI prints status, duration, log path, and result. Process pools are configured in host code; the runner drives thread-mode runs. Exit codes: `0` ok, `1` the run raised, `2` usage/config error.

### Headless run API

`sequence_extensions.flow_runner.headless` is the one importable run unit: it loads a module, selects a flow, gates the plan, runs or resolves it, and returns a `HeadlessRun` or `HeadlessInspection`; the CLI is a thin adapter over it. The [flow-plan/4 graph contract](/packages/flow/docs/breakdown/02-architecture/flow-plan-4-is-the-wire-contract.md) owns the document shape and current-only behavior.

- `load_flow_module(source)` — import a dotted module, a `.py` file (by path, under a synthetic module name), or a package directory (dotted import with its parent on `sys.path`). Raises `ValueError` for a non-`.py` file, `FileNotFoundError` for a missing path, and `ImportError` on a load failure.
- `select_flow(module, flow_name=None)` — the module's only node, or the exact `flow_name`; raises `ValueError` with the available names otherwise. `run_flow` and `resolve_flow` first use a v4 document's real root and validate any explicit name against it.
- `require_plan_document(document)` — return `document` unchanged only when its `schema` is `flow-plan/4`; raise `ValueError` otherwise.
- `run_flow(source, *, flow_name=None, document=None, root_inputs=None, overrides=(), log=None, cwd=None, plan_only=False, expand_auto=True, executor_options=None)` — restore current v4 for unvalidated display or construct fresh, apply explicit root and occurrence overrides, and export v4. With `plan_only=True`, `expand_auto=False` performs zero body calls and returns unvalidated saved exploration; `expand_auto=True` synchronizes current code and overrides before effective-auto expansion. Execute always synchronizes current code, recomposes fresh without a preliminary Resolve, and returns a post-execution view with preserved overrides and no outcomes. `executor_options` are `FlowExecutor` keywords (`max_workers`, `process_workers`, `fixed_clock`, `name`); `log` sets the log directory. `cwd` is process-global and restored on exit. Returns a `HeadlessRun`.
- `HeadlessRun` — frozen dataclass with `flow_name`, `plan`, and `run` (`None` for plan-only); `to_dict()` returns `{"flow_name", "plan", "run"}` with the run's `result` projected to deterministic plain data.
- `resolve_flow(source, *, flow_name=None, document=None, root_inputs=None, overrides=(), target=None, cwd=None, executor_options=None)` — restore/build, synchronize current code and explicit overrides, then resolve the effective `auto_resolve` frontier or one `target` occurrence with only required prerequisites. `target` is `{name}` or `{name, path, instance}` (`path` and `instance` together), and an unknown target raises `ValueError`. Return a `HeadlessInspection` containing the enlarged v4 view and separate provisional node snapshots; the plan contains no provisional values and no run log is written. `cwd` is restored on exit.
- `HeadlessInspection` — frozen dataclass with `flow_name`, `plan`, and `nodes` snapshots (`name`, `path`, `instance`, `provisional`, `value`, where `value` is `None` when not provisional); `to_dict()` returns `{"flow_name", "plan", "nodes"}`.
- `json_safe(value)` — deterministic JSON-safe projection of a result value (sets, paths, bytes, non-finite numbers, cycles, and containers).
- `project_run(run)` — project a run account to plain JSON-safe data, or `None` when no run exists.

```python
from pathlib import Path

from sequence_extensions.flow_runner.headless import run_flow

headless = run_flow(
    "flows.py",
    flow_name="campaign",
    root_inputs={"cases_dir": Path("cases"), "out_dir": Path("_out"), "tolerance": 1.5},
    cwd="packages/runner/examples/flow_runner",
    plan_only=True,
    expand_auto=False,
)
print(headless.flow_name)  # campaign
print(headless.plan["schema"])  # flow-plan/4
```

The full runnable version — load `flows.py`, select `campaign`, gate the
committed `plan.json`, run `plan_only` and a real run with scratch under
`_out/`, and project `HeadlessRun.to_dict()` — is split between the small
functions in
[`packages/runner/examples/flow_runner/headless_demo.py`](/packages/runner/examples/flow_runner/headless_demo.py)
and the command-line entry point
[`packages/runner/examples/cli.py`](/packages/runner/examples/cli.py). Run it
from the workspace root with `.venv/bin/python packages/runner/examples/cli.py`
(`--project-dir`, `--plan`, and `--log-dir` override the defaults); see
[`examples/README.md`](/packages/runner/examples/README.md) for its output.
