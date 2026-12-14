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

`PLAN` is optional so `--list` works without one; `-` reads the plan from stdin. `--module` is a dotted module name, imported like any other. `--flow` selects the root; if it is omitted and the module defines exactly one node, that node is used, otherwise it is a usage error. `--log DIR` overrides the plan's log location (the document never stores it).

The runner loads the JSON document and checks `schema == "flow-plan/2"` (invalid JSON, a non-object, or the wrong schema exits 2), imports the module, scans it for the `__node__` marker, and calls `execute_plan`, which builds the root kwargs, node registry, per-node policies, and `RunOptions` from the document. Status, duration, log path, and result go to stdout. Flow selection is never read from the plan, and process pools are constructed in code (the runner drives thread-mode runs). Exit codes: `0` ok, `1` the run raised, `2` usage/config error.

### Headless run API

`sequence_extensions.flow_runner.headless` is the one importable run unit: it
loads a module, selects a flow, gates the plan, and runs it, returning a
`HeadlessRun`; the `flow-runner` CLI is a thin adapter over it. The `flow-plan/2`
document shape itself is owned by [flow-plan/2](/packages/flow/docs/breakdown/02-architecture/flow-plan-2-is-the-wire-contract.md).

- `load_flow_module(source)` — import a dotted module, a `.py` file (by path, under a synthetic module name), or a package directory (dotted import with its parent on `sys.path`). Raises `ValueError` for a non-`.py` file, `FileNotFoundError` for a missing path, and `ImportError` on a load failure.
- `select_flow(module, name=None)` — the module's only node, or the exact `name`; raises `ValueError` with the available names otherwise.
- `require_plan_document(document)` — return `document` unchanged when its `schema` is `flow-plan/2`; raises `ValueError` otherwise.
- `run_flow(source, *, flow_name=None, document=None, seed=None, overrides=(), options=None, log=None, cwd=None, plan_only=False)` — load, select, plan (`plan_document` with `seed`) or merge `overrides` (`apply_override`), gate the schema, then run (`execute_plan`). `cwd` is process-global and restored on exit. Returns a `HeadlessRun`.
- `HeadlessRun` — frozen dataclass with `flow_name`, `document`, and `run` (`None` for plan-only); `to_dict()` returns `{"flow_name", "plan", "run"}` with the run's `result` encoded by `jsonable`.

```python
from sequence_extensions.flow_runner.headless import run_flow

headless = run_flow(
    "packages/runner/examples/flow_runner/flows.py", flow_name="campaign", plan_only=True
)
print(headless.flow_name)  # campaign
print(headless.document["schema"])  # flow-plan/2
```
