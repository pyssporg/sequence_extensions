# GUI breakdown — seq_ext_gui

Current-state record for the local, offline web GUI that previews, resolves, edits, and executes a `flow-plan/4` document. The GUI ships as its own distribution, `sequence-extensions-gui`, and depends one way on the engine: it imports the public headless run API, and the engine never imports `seq_ext_gui`. For GUI authors and agents.

## Scope

One user runs the GUI on one machine. It previews a flow's plan as a graph, edits plan parameters and per-node policy, executes the plan, and streams the run log while the run continues. It edits only the `flow-plan/4` document: `.py` flow files stay read-only, and the GUI writes no project files. Scheduling, code editing, history, and multi-user service stay out of scope.

## Public interface

- The import package is `seq_ext_gui`, and the `seq-ext-gui` console script starts the server on `127.0.0.1:8765` by default.
- The HTTP API is a same-origin JSON surface for health, tree, file, schema, evaluate, discover, resolve, execute, and jobs, plus one SSE stream; the static front end is `index.html`, `styles.css`, `app.js`, `plan.js`, `run.js`, and `graph.js`.
- The wire contract is the engine's published `flow-plan/4` JSON Schema only; the GUI keeps no document model of its own and derives parameter and policy form fields from the current artifact. Older versions are rejected as unsupported.
- The user and wire guides are in `packages/gui/docs/gui.md` and `packages/gui/docs/gui-architecture.md`.

## How to read this record

Enter through `INDEX.md`; each layer folder carries a README and generated INDEX. The GUI splits into browser, HTTP API, job manager, and one worker subprocess per job; the API never imports the engine or a user flow module, every job runs in its own process group, paths resolve inside the configured project root, and the engine border is one way. Install with `pip install "sequence-extensions-flow[gui]"`, start with `seq-ext-gui --project-root packages/gui/examples/imaginary_flow`, and open `http://127.0.0.1:8765`.
