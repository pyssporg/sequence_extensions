# seq_ext_gui — the local web GUI

The local, offline web GUI for the [flow engine](../flow/README.md): build and
inspect a flow's plan as a dependency graph, edit plan parameters and policy,
execute, and watch the run log stream. It consumes the `flow-plan/3` wire
contract and does not re-implement the engine.

- Import path: `seq_ext_gui`, shipped as the `sequence-extensions-gui`
  distribution and pulled in by the umbrella's optional `gui` extra.
- Code: [`src/seq_ext_gui/`](src/seq_ext_gui/).
- Tests: [`tests/`](tests/).
- Details: [GUI guide](docs/gui.md) and [GUI architecture](docs/gui-architecture.md).
- Runnable sample: [`examples/imaginary_flow/`](examples/imaginary_flow/).

## Run the sample

```bash
source .venv/bin/activate
seq-ext-gui --project-root packages/gui/examples/imaginary_flow
# open http://127.0.0.1:8765
```

Pick `flows.py` to import the module and discover its node cards. Selecting
`pipeline` automatically composes the root and synchronizes the dependency graph
through `/api/evaluate` without executing child node bodies, creating provisional
values, writing child artifacts, or writing a run log. Importing `plan.json`
applies its values and automatically reconciles them. Root-input edits debounce
into one latest-value synchronization while the current graph stays visible;
**Execute**, **Export plan**, and **Resolve node** wait for current
synchronization. Selecting an existing graph occurrence only selects it. The
sample also ships `inspect_pipeline`: select its card to show the
`expand_branches` frontier, then explicitly select **Resolve node** or
double-click an occurrence to update the same plan and inspection overlay.
Resolution can execute dependencies and write artifacts, but writes no run log.
The editor shows provisional resolved, unresolved, resolving, and stale states
outside `flow-plan/3`. Only **Execute** writes a run log. The
[sample README](examples/imaginary_flow/README.md) lists the branching stages,
per-run outputs, and the `flow-runner` fallback.

## Boundaries

The dependency is one-way: the GUI imports the engine, the engine never imports
`seq_ext_gui` — see
[how the GUI stays decoupled from the engine](/packages/gui/docs/breakdown/02-architecture/how-the-gui-stays-decoupled-from-the-engine.md).
`flow-plan/3` is the wire contract between plan writers, the runner, and the
GUI; its shape is owned by the engine in
[flow-plan/3 is the graph contract](../flow/docs/breakdown/02-architecture/flow-plan-3-is-the-wire-contract.md).

## Breakdown

The authoritative GUI breakdown is [package breakdown](/packages/gui/docs/breakdown/README.md).
Its place in the workspace is recorded in the [umbrella breakdown](/packages/umbrella/docs/breakdown/README.md).
