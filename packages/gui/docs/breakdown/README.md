# GUI breakdown — seq_ext_gui

Current-state record for the local, offline web GUI that previews, edits, and executes a `flow-plan/2` document. The GUI ships as its own distribution, `sequence-extensions-gui`, and depends one way on the engine: it imports the public headless run API, and the engine never imports `seq_ext_gui`. For GUI authors and agents.

## Purpose and scope

One user runs the GUI on one machine. It previews a flow's plan as a graph, edits plan parameters and per-node policy, executes the plan, and streams the run log while the run continues. It edits only the `flow-plan/2` document: `.py` flow files stay read-only, and the GUI writes no project files. Scheduling, code editing, history, and multi-user service stay out of scope.

## Public interface

- Import package `seq_ext_gui`; the `seq-ext-gui` console script starts the server on `127.0.0.1:8765` by default.
- HTTP API: same-origin JSON endpoints for health, tree, file, evaluate, execute, and jobs, plus one SSE stream; the static front end is `index.html`, `app.js`, `graph.js`, and `styles.css`.
- Wire contract: the engine's published `flow-plan/2` JSON Schema. The GUI keeps no document model of its own.
- Guides: [GUI guide](/packages/gui/docs/gui.md) for users and [GUI architecture](/packages/gui/docs/gui-architecture.md) for the wire contract.

## Intent and product

Why the GUI exists beside the engine and CLI, who runs it, and what it refuses to do.

- **INFO-025** [Why the GUI exists](/packages/gui/docs/breakdown/00-intent/gui-application/why-the-gui-exists.md)
- **INFO-026** [Who uses the GUI](/packages/gui/docs/breakdown/00-intent/gui-application/who-uses-the-gui.md)
- **INFO-027** [What is out of scope](/packages/gui/docs/breakdown/00-intent/gui-application/what-is-out-of-scope.md)
- **INFO-028** [How the GUI relates to the engine and CLI](/packages/gui/docs/breakdown/00-intent/gui-application/how-the-gui-relates-to-the-engine-and-cli.md)

The one product requirement the GUI owes its operator.

- **REQ-002** [The GUI is local and offline](/packages/gui/docs/breakdown/01-product/gui-application/the-gui-is-local-and-offline.md)

The core use cases the browser realizes.

- **CP-038** [See the plan as a simple graph](/packages/gui/docs/breakdown/01-product/use-cases/gui/see-the-plan-as-a-simple-graph.md)
- **CP-062** [Watch a run while it runs](/packages/gui/docs/breakdown/01-product/use-cases/gui/watch-a-run-while-it-runs.md)

## Architecture

The GUI splits into browser, HTTP API, job manager, and one worker subprocess per job. The API never imports the engine or a user flow module; the worker alone calls the headless run API. Every job runs in its own process group, every accepted path resolves inside the configured project root, and the engine border is one way.

- **INFO-029** [How the GUI is split into processes](/packages/gui/docs/breakdown/02-architecture/gui-application/how-the-gui-is-split-into-processes.md)
- **INFO-030** [Why every job runs in a subprocess](/packages/gui/docs/breakdown/02-architecture/gui-application/why-every-job-runs-in-a-subprocess.md)
- **INFO-031** [How overrides reach the engine](/packages/gui/docs/breakdown/02-architecture/gui-application/how-overrides-reach-the-engine.md)
- **INFO-032** [How the browser learns about a running job](/packages/gui/docs/breakdown/02-architecture/gui-application/how-the-browser-learns-about-a-running-job.md)
- **INFO-033** [What crosses the wire between API and worker](/packages/gui/docs/breakdown/02-architecture/gui-application/what-crosses-the-wire-between-api-and-worker.md)
- **INFO-034** [How project paths are confined](/packages/gui/docs/breakdown/02-architecture/gui-application/how-project-paths-are-confined.md)
- **INFO-035** [How the graph is laid out offline](/packages/gui/docs/breakdown/02-architecture/gui-application/how-the-graph-is-laid-out-offline.md)
- **INFO-047** [How the GUI stays decoupled from the engine](/packages/gui/docs/breakdown/02-architecture/gui-application/how-the-gui-stays-decoupled-from-the-engine.md)

## Implementation

Source lives in `/packages/gui/src/seq_ext_gui/` and its static assets in `/packages/gui/src/seq_ext_gui/static/`. `/packages/gui/pyproject.toml` declares distribution `sequence-extensions-gui`, its static data, and the `seq-ext-gui` script; the umbrella distribution `sequence-extensions-flow` pulls the GUI through its `gui` extra.

- **INFO-036** [Which files make up the package](/packages/gui/docs/breakdown/03-implementation/gui-application/which-files-make-up-the-package.md)
- **INFO-037** [What the HTTP API exposes](/packages/gui/docs/breakdown/03-implementation/gui-application/what-the-http-api-exposes.md)
- **INFO-038** [How the worker is invoked](/packages/gui/docs/breakdown/03-implementation/gui-application/how-the-worker-is-invoked.md)
- **INFO-039** [How the server is configured](/packages/gui/docs/breakdown/03-implementation/gui-application/how-the-server-is-configured.md)
- **INFO-040** [What the browser UI consists of](/packages/gui/docs/breakdown/03-implementation/gui-application/what-the-browser-ui-consists-of.md)
- **INFO-041** [How the engine dependency is wired](/packages/gui/docs/breakdown/03-implementation/gui-application/how-the-engine-dependency-is-wired.md)
- **INFO-048** [How a plan document is validated](/packages/gui/docs/breakdown/03-implementation/gui-application/how-a-plan-document-is-validated.md)

## Verification

Tests live in `/packages/gui/tests/`; `pytest packages/gui/tests` collects 106 tests across eight modules. The suite proves the static assets, engine adapter, schema validation, API, and job lifecycle; the browser walkthrough stays manual.

- **TEST-001** [What the test suite proves](/packages/gui/docs/breakdown/04-verification/gui-application/what-the-test-suite-proves.md)
- **TEST-002** [How a change is accepted end to end](/packages/gui/docs/breakdown/04-verification/gui-application/how-a-change-is-accepted-end-to-end.md)
- **TEST-003** [What runs in CI](/packages/gui/docs/breakdown/04-verification/gui-application/what-runs-in-ci.md)
- **TEST-004** [What is not verified](/packages/gui/docs/breakdown/04-verification/gui-application/what-is-not-verified.md)

## Operation

Install the umbrella plus GUI with `pip install "sequence-extensions-flow[gui]"`, or the GUI alone with `pip install sequence-extensions-gui`. Start it with `seq-ext-gui --project-root packages/gui/examples/imaginary_flow`, open `http://127.0.0.1:8765`, then choose `flows.py` and `plan.json`.

- **INFO-042** [How to run the GUI locally](/packages/gui/docs/breakdown/05-operation/gui-application/how-to-run-the-gui-locally.md)
- **INFO-043** [How to set up and test the project](/packages/gui/docs/breakdown/05-operation/gui-application/how-to-set-up-and-test-the-project.md)
- **INFO-044** [Where job artifacts go](/packages/gui/docs/breakdown/05-operation/gui-application/where-job-artifacts-go.md)
