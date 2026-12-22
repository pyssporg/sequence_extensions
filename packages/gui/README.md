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
`pipeline` creates only a local root draft; press **Plan** to compose the root
and build the dependency graph without executing child node bodies. Importing
`plan.json` also creates a local draft, so press **Plan** to reconcile its
committed values. Root-input edits mark the draft stale while leaving the old
graph inspectable; **Plan** is required before **Execute**, **Export plan**, or
**Resolve node**. The sample also ships `inspect_pipeline`: select its card and
press **Plan** to show only the `expand_branches` frontier. Select
`expand_branches` and press **Resolve node** (or double-click the node) to
expand the branch graph; resolution can execute dependencies and write
artifacts, but writes no run log. Select a child node and resolve it to show its
provisional resolved value. The right-hand node editor also toggles the selected
occurrence's `auto_resolve` flag in the plan. Only **Execute** writes a run log.
The [sample README](examples/imaginary_flow/README.md) lists the branching
stages, per-run outputs, and the `flow-runner` fallback.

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
