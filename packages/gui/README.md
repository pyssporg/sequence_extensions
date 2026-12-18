# seq_ext_gui — the local web GUI

The local, offline web GUI for the [flow engine](../flow/README.md): preview a
flow's dependency graph, edit plan parameters and policy, execute, and watch the
run log stream. It consumes the `flow-plan/3` wire contract and does not
re-implement the engine.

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

Pick `flows.py`, select the `pipeline` node, press **Evaluate**, or import
`plan.json` for the committed defaults. Change the root `simulations` input and
press **Evaluate** to rebuild the fan-out before **Execute**. The sample also
ships the `inspect_pipeline` flow: select it, press **Evaluate** to show the
`expand_branches` frontier, select `expand_branches`, and press **Resolve node**
to expand the branch graph; select a child node and press **Resolve node** to
show its provisional resolved value. The sample's
`inspect_cli.py` demonstrates the same selective resolution and argument
override from the command line. The [sample README](examples/imaginary_flow/README.md)
lists the branching stages, per-run outputs, and the `flow-runner` fallback.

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
