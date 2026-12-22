# seq-ext-gui

Local web GUI for the [`sequence_extensions`](../../../README.md)
flow engine. Point it at a workflow module, import a `flow-plan/3` JSON draft
(or select a flow and press **Plan**), see the dependency graph, edit parameters
and per-node policy, then press **Execute** and watch the run log stream in. The
plan imports and exports as one JSON document and is the only runner
configuration.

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

Pick `flows.py` in the left panel's file tree (expand folders as needed).
Discovery imports the module and lists its node cards, including each docstring
summary, remaining description, and signature. Selecting a card creates only a
local root draft. Selection, parameter and policy editing, and plan import do
not compose the root. Press **Plan** to compose the root and build the full
dependency graph without executing child node bodies.

The sample's root `simulations` parameter controls its branch count. Editing it
marks the existing draft stale and leaves the old graph inspectable. Press
**Plan** to rebuild the fan-out; **Execute**, **Export plan**, and **Resolve
node** stay disabled until the current draft plans successfully. A flow with
required root inputs stays not planned until those inputs are valid; planning
cannot invent values for them. Use **Export plan** after planning to download
the current document as `plan.json`.

Click `README.md`, CSV, JSON, or JSONL files to open them in a read-only text
viewer. Opening JSON never imports a plan. To import `plan.json` or another plan
document as a local draft, use the viewer's explicit **Import flow-plan/3 plan**
button or the graph toolbar's **Import plan** file picker, then press **Plan**
to reconcile it with the selected module. The viewer accepts UTF-8 `.py`,
`.json`, `.jsonl`, `.md`, and `.csv` regular files up to 1 MiB, rejects other or
binary files, and confines every path to the selected project root. Python files
still select flows when clicked in the project tree; the text API remains
read-only.

The sample also contains the `inspect_pipeline` flow for selective resolution.
Select `inspect_pipeline` and press **Plan** to show only the `expand_branches`
frontier. Select `expand_branches` and press **Resolve node** (or double-click it
with the left button) to expand the branch graph. Select a child node and resolve
it to show its provisional resolved value. Resolve can execute the selected node
and its dependencies and can write artifacts, but writes no run log; only
**Execute** writes one.

The **History** selector lists finished execute jobs for the selected project
root during the current server session. Selecting an entry replays its log and
restores its result banner. The banner distinguishes **execution status** from
**returned result** and shows job/run identity and the log path when available;
**Open log** opens the raw JSONL in the safe viewer. Starting another run or
pressing **Clear** does not remove earlier history entries. History is in memory,
not a cross-restart database.

Options: `--host`, `--port`, `--project-root`; `SEQ_EXT_GUI_PROJECT_ROOT` is the
environment fallback. The **Project root** field switches directories without a
restart; a running job must finish first.

## What it can and cannot change

Root inputs and unbound node parameters can be edited in the plan; values the
flow binds explicitly are marked `read_only` by the engine and shown read-only.
Per-node policy edits go into `plan.nodes[].policy` and reach the engine through
the plan document (`lazy_root(..., plan=...)` creates the root handle and `construct(handle, plan=...)` builds the graph) and `FlowExecutor.override`
semantics; edits target one occurrence by identity (`name #instance`). The
**Resolve node** button (`#resolve-node`) is enabled for a selected non-root
plan node once a complete plan has been built, and double-clicking a graph node
with the left button resolves it directly; both post the selected target identity
`{name, path, instance}` to `/api/resolve`, expand the node's inner work, replace
the plan with the returned document, record provisional snapshots in a separate
inspection map, preserve the selection, and show a "Provisional resolved value"
block in the editor. The node editor's `auto_resolve` checkbox edits
`plan.nodes[].auto_resolve` for that occurrence; planning and **Resolve** carry
it through the plan. Resolution is not side-effect-free: it can execute dependencies and
node work and can write artifacts, but writes no run log. Only **Execute** writes
one. The
plan document stays a pure engine `flow-plan/3`; the browser derives parameter
display metadata from the engine's `read_only` and `reason` fields and keeps
provisional snapshots out of the plan. The
override semantics are owned by
[how overrides reach the engine](/packages/gui/docs/breakdown/02-architecture/how-overrides-reach-the-engine.md)
and [override an input for one node occurrence](/packages/flow/docs/breakdown/01-product/use-cases/planning/override-an-input-for-one-node-occurrence.md).

Executor settings (`max_workers`, `fixed_clock`, ...) belong to the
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
