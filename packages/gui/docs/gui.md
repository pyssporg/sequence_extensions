# seq-ext-gui

Local web GUI for the [`sequence_extensions`](../../../README.md)
flow engine. Point it at a workflow module or import a `flow-plan/4` JSON plan,
watch the dependency graph synchronize automatically, edit parameters and
per-node policy, then press **Execute** and watch the run log stream in. The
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
summary, remaining description, and signature. Selecting a card uses discovery
parameters only until the first valid v4 plan returns. An `auto_resolve=false`
root starts root-only with zero child node bodies. Enable root `auto_resolve` or
explicitly Resolve the real root to expand exploration. Complete v4
structure remains visible while root edits and imports synchronize.

The sample's root `simulations` parameter controls its branch count. Root-input
edits debounce into one latest-value synchronization and leave the current graph
inspectable. **Execute**, **Export plan**, and **Resolve node** wait for current
successful synchronization. Required root inputs name the missing values and
pause synchronization until the user supplies them. Use **Export plan** after
synchronization to download the current document as `plan.json`. An unmodified
strict restore reproduces its input exactly and stays `saved exploration ·
unvalidated`; edits become `edited · unvalidated`, and successful results become
synchronized through the additive `plan_synchronized` result flag.

Click `README.md`, CSV, JSON, or JSONL files to open them in a read-only text
viewer. Opening JSON never imports a plan. To import `plan.json` or another plan
document, use the viewer's explicit **Import flow plan** button or the
graph toolbar's **Import plan** file picker. Import applies the document and
automatically reconciles it with the selected module. Importing before choosing
a flow file retains the draft; the next file selection discovers the module,
applies the imported document's real root, and evaluates the preserved values.
Older plan versions are rejected as unsupported without changing the active plan. The viewer accepts
UTF-8 `.py`,
`.json`, `.jsonl`, `.md`, and `.csv` regular files up to 1 MiB, rejects other or
binary files, and confines every path to the selected project root. Python files
still select flows when clicked in the project tree; the text API remains
read-only.

The sample also contains the `inspect_pipeline` flow for selective resolution.
Select `inspect_pipeline` and explicitly Resolve its real root to expose
`expand_branches`. Select `expand_branches` and press **Resolve node** (or double-click it
with the left button) to expand the branch graph. Select a child node and resolve
it to update the same graph with its provisional resolved value. Editing an
occurrence marks it and every transitive downstream resolution stale while
preserving unrelated and upstream resolved values. Resolve can execute the
selected node and its dependencies and can write artifacts, but writes no run
log; only **Execute** writes one. At completion, the returned post-execution
plan replaces the active override-and-exploration view and reveals actual executed children
with root and descendant overrides preserved. Failed completion prefers the
runner's attached partial structure over the stale input document and exposes
actual children and failure states. Failure before synchronization stays saved
or edited/unvalidated; failure with a Run is synchronized. Earlier inspection
values become stale, and run states map only by exact `(node, path, instance)`
identity, not arguments or arrival order. History replay does not replace the
active plan.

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
Root-input edits update `parameters`; non-root parameter, policy, and
`auto_resolve` edits upsert exact-identity entries in `overrides` while cached
values update only the view. Cached metadata never decides whether an override
may execute.
Every tagged value except `path` is read-only in structural form. Float tags
preserve finite form (`1.0`), negative zero (`-0.0`), and non-finite values;
unsafe integers retain exact decimal text. Path edits preserve the existing
tag. Unsafe discovery defaults remain exact read-only decimal strings until
fresh construction decodes them. The
[browser display contract](breakdown/03-implementation/what-the-browser-ui-consists-of.md)
owns these limits.
Per-node policy edits upsert partial policy in exact-identity `overrides`
entries; cached `plan.nodes[].policy` changes only the view. The complete
document passes through `lazy_root(..., plan=...)` and `construct(handle,
plan=...)`, and current code decides code-wins during synchronization. The
**Resolve node** button (`#resolve-node`) is enabled for a selected non-root
plan node once a complete plan has been built, and double-clicking a graph node
with the left button resolves it directly; both post the selected target identity
`{name, path, instance}` to `/api/resolve`, expand the node's inner work, update
the same plan view, preserve the active occurrence when it still exists, and
show provisional resolved, unresolved, resolving, or stale details through a
separate inspection overlay. The node editor's `auto_resolve` checkbox upserts
that exact occurrence in `overrides`; planning and **Resolve** apply the flag
after current-code synchronization. Resolution is not side-effect-free: it can execute dependencies and
node work and can write artifacts, but writes no run log. Only **Execute** writes
one. The
plan document stays a pure engine `flow-plan/4`; the browser derives parameter
display metadata from the engine's `read_only` and `reason` fields and keeps
provisional snapshots out of the plan. The
override semantics are owned by
[how overrides reach the engine](/packages/gui/docs/breakdown/02-architecture/how-overrides-reach-the-engine.md)
and [override an input for one node occurrence](/packages/flow/docs/breakdown/01-product/use-cases/planning/override-an-input-for-one-node-occurrence.md).

Executor settings (`max_workers`, `fixed_clock`, ...) belong to the
`FlowExecutor` in host code, not to the document; the log directory stays per
run and is not part of the document either. A v4 document carries its real
root; older plan versions are rejected as unsupported.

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
