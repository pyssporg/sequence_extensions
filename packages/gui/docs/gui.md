# seq-ext-gui

Local web GUI for the [`sequence_extensions`](../../../README.md)
flow engine. Point it at a workflow module, import a `flow-plan/3` JSON plan
(or build one from the module), press **Evaluate** to see the dependency
graph, edit parameters and per-node policy, then press **Execute** and watch
the run log stream in. The plan imports and exports as one JSON document and is
the only runner configuration.

Offline operation, subprocess isolation, and the process split are owned by the
breakdown: [why every job runs in a subprocess](/packages/gui/docs/breakdown/02-architecture/why-every-job-runs-in-a-subprocess.md)
and [how the GUI is split into processes](/packages/gui/docs/breakdown/02-architecture/how-the-gui-is-split-into-processes.md).

## Install (development)

The GUI ships as its own distribution, `sequence-extensions-gui`, pulled in by
the umbrella's `gui` extra. The tests live in `packages/gui/tests/`.

```bash
./setup.sh                   # .venv at the repo root, all packages editable
source .venv/bin/activate
pytest packages/gui/tests
ruff check packages tests   # one root config governs the workspace
```

`setup.sh` creates the repo-root `.venv` with `python3.11` and installs every
package editable, plus the dev and GUI extras.

## Run

```bash
source .venv/bin/activate
seq-ext-gui --project-root packages/gui/examples/imaginary_flow
# open http://127.0.0.1:8765
```

Pick `flows.py` and its `plan.json` in the left panel's file tree (expand folders
as needed; clicking the JSON imports it), press **Evaluate**, click a node, edit
a parameter or policy that the flow leaves unset, press **Execute**. The sample's
root `simulations` parameter controls its branch count: change it and press
**Evaluate** to rebuild the plan before executing. A flow with required root inputs needs its plan
imported first; Evaluate alone cannot invent those values. Use **Export plan**
(in the graph toolbar) to download the current document as `plan.json`.

The sample also contains the `inspect_pipeline` flow and `inspect_cli.py` for
selective resolution and argument override. The GUI preview stops at the
constructed plan: it only constructs and executes plans and does not resolve
nodes, so `inspect_pipeline` previews only its `expand_branches` frontier while
the inspection CLI resolves it.

Options: `--host`, `--port`, `--project-root`; `SEQ_EXT_GUI_PROJECT_ROOT` is the
environment fallback. The **Project root** field switches directories without a
restart; a running job must finish first.

## What it can and cannot change

Root inputs and unbound node parameters can be edited in the plan; values the
flow binds explicitly are marked `read_only` by the engine and shown read-only.
Per-node policy edits go into `plan.nodes[].policy` and reach the engine through
the plan document (`construct(..., plan=...)`) and `FlowExecutor.override`
semantics; edits target one occurrence by identity (`name #instance`). The
override semantics are owned by
[how overrides reach the engine](/packages/gui/docs/breakdown/02-architecture/how-overrides-reach-the-engine.md)
and [override an input for one node occurrence](/packages/flow/docs/breakdown/01-product/use-cases/planning/override-an-input-for-one-node-occurrence.md).

Executor settings (`max_workers`, `summary`, `fixed_clock`, ...) belong to the
`FlowExecutor` in host code, not to the document; the log directory stays per
run and is not part of the document either. Flow selection is external: the
node list chooses the root node and is never written into the plan.

See [`gui-architecture.md`](gui-architecture.md) for the wire contract and
the subprocess protocol.

## Breakdown

The repository's product breakdown lives at
[the umbrella breakdown](/packages/umbrella/docs/breakdown/README.md); the [GUI breakdown](/packages/gui/docs/breakdown/README.md)
holds the GUI leaves. This page is the GUI front door;
[`gui-architecture.md`](gui-architecture.md) is the derived implementation
narrative.

## Layout

The module roles and static files are owned by
[which files make up the package](/packages/gui/docs/breakdown/03-implementation/which-files-make-up-the-package.md).
