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

`PLAN` is optional so `--list` works without one; `-` reads the plan from stdin. `--module` is a dotted module name, imported like any other. `--flow` selects the root; if it is omitted and the module defines exactly one node, that node is used, otherwise it is a usage error. `--log DIR` sets the run-log directory (executor settings never live in the document).

The runner loads the JSON document and checks `schema == "flow-plan/3"` (invalid JSON, a non-object, or the wrong schema exits 2), imports the module, scans it for the `__node__` marker, and delegates to the headless API: it creates the root handle with `FlowExecutor.lazy_root(node, plan=...)`, constructs the graph with `FlowExecutor.construct(handle, plan=..., expand=True)`, runs it with `FlowExecutor.run`, and prints status, duration, log path, and result. Flow selection is never read from the plan, and process pools are configured in host code; the runner drives thread-mode runs. Exit codes: `0` ok, `1` the run raised, `2` usage/config error.

### Headless run API

`sequence_extensions.flow_runner.headless` is the one importable run unit: it
loads a module, selects a flow, gates the plan, runs or resolves it, and returns
a `HeadlessRun` or a `HeadlessInspection`; the `flow-runner` CLI is a thin adapter
over it. The
`flow-plan/3` document shape itself is owned by
[flow-plan/3 is the graph contract](/packages/flow/docs/breakdown/02-architecture/flow-plan-3-is-the-wire-contract.md).

- `load_flow_module(source)` — import a dotted module, a `.py` file (by path, under a synthetic module name), or a package directory (dotted import with its parent on `sys.path`). Raises `ValueError` for a non-`.py` file, `FileNotFoundError` for a missing path, and `ImportError` on a load failure.
- `select_flow(module, flow_name=None)` — the module's only node, or the exact `flow_name`; raises `ValueError` with the available names otherwise.
- `require_plan_document(document)` — return `document` unchanged when its `schema` is `flow-plan/3`; raises `ValueError` otherwise.
- `run_flow(source, *, flow_name=None, document=None, root_inputs=None, overrides=(), log=None, cwd=None, plan_only=False, executor_options=None)` — load, select, create the root handle with `FlowExecutor.lazy_root`, and build the graph with `FlowExecutor.construct` from the root inputs or a supplied document (`lazy_root`/`construct` with `plan=...`), apply overrides through `FlowExecutor.override` (a node override may also carry `auto_resolve: bool`), export the `flow-plan/3` document with `FlowExecutor.export_plan`, and (unless `plan_only`) run it. `executor_options` are `FlowExecutor` keywords (`max_workers`, `process_workers`, `summary`, `fixed_clock`, `name`); `log` sets the log directory. `cwd` is process-global and restored on exit. Returns a `HeadlessRun`.
- `HeadlessRun` — frozen dataclass with `flow_name`, `plan`, and `run` (`None` for plan-only); `to_dict()` returns `{"flow_name", "plan", "run"}` with the run's `result` projected to deterministic plain data.
- `resolve_flow(source, *, flow_name=None, document=None, root_inputs=None, overrides=(), target=None, cwd=None, executor_options=None)` — load, select, create the root handle with `FlowExecutor.lazy_root`, and build the graph from the root inputs or a supplied document (`lazy_root`/`construct` with `plan=...`), apply overrides (a node override may also carry `auto_resolve: bool`), and resolve the `auto_resolve` frontier or the `target` occurrence (running its prerequisites as needed); `target` is `{name}` or `{name, path, instance}` (both `path` and `instance` or neither), and an unknown target node raises `ValueError`. It parses the target first, applies overrides once, and re-locates the target before resolving. Export the plan with values and return a `HeadlessInspection` whose node snapshots come from the flow resolve snapshot; no run log is written. `cwd` is process-global and restored on exit.
- `HeadlessInspection` — frozen dataclass with `flow_name`, `plan`, and `nodes` snapshots (`name`, `path`, `instance`, `provisional`, `value`, where `value` is `None` when not provisional); `to_dict()` returns `{"flow_name", "plan", "nodes"}`.
- `json_safe(value)` — deterministic JSON-safe projection of a result value (sets, paths, bytes, non-finite numbers, cycles, and containers).
- `project_run(run)` — project a run account to plain JSON-safe data, or `None` when no run exists.

```python
from sequence_extensions.flow_runner.headless import run_flow

headless = run_flow(
    "packages/runner/examples/flow_runner/flows.py", flow_name="campaign", plan_only=True
)
print(headless.flow_name)  # campaign
print(headless.plan["schema"])  # flow-plan/3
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
