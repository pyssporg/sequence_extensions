---
id: INFO-040
type: info
title: What the browser UI consists of
summary: Six static files, pure plan and run modules, plan import/export panel, SVG graph, no build step
date: 2026-11-12
status: current
---

# What the browser UI consists of

## Purpose

The reader modifying the front end uses this leaf to see what the browser UI consists of and how it binds to the plan; without it, the static assets and their state model are unclear.

---

The UI is six static files of vanilla JavaScript and CSS, loaded directly with no build or network step.

- The files are `index.html`, `styles.css`, `app.js`, `plan.js`, `run.js`, and `graph.js`; `app.js` imports the three ES modules, and `styles.css` styles provisional nodes and resolved values.
- `plan.js` is pure data helpers — `SCHEMA_MARKER`, `nodeKey`, `clonePlan`, `normalizePlan`, `paramDisplay`, `planDocument`, `buildRootPlan`, and `indexResolved` — with no DOM, network, or plan display fields.
- `run.js` is pure run-state projection — `pathKey`, `buildRunState`, `matchRunNode`, `applyRunRecord`, and `computeRunStates`; `app.js` owns the controller and DOM.
- Selecting a flow card (or a single-flow auto-selection after `.py` selection) builds a root-only draft with `buildRootPlan(card)`, renders its root node and parameters, and auto-calls `/api/evaluate`; there is no Evaluate button and no preview/dirty state.
- Root parameter edits debounce (~300ms) and auto-replan when required inputs are valid; node parameter, policy, and `auto_resolve` edits mutate the local plan and do not replan. Plan state carries `planning`, `draft`, and a monotonic `planToken` to ignore stale responses.
- `state.plan` is a pure engine `flow-plan/3` document; `state.inspection` is a separate Map from `result.resolved`; `state.selectedKey` is an identity key or `ROOT_NODE_ID`.
- The project-root text field and **Open** button call `PUT /api/root`, clear the old selection, and reload the tree.
- The project files are a nested `role="tree"` list with lazy, cached directory expansion; **Open** also refreshes the root and expanded directories when the path is unchanged and keeps the selected `.py` highlighted.
- The graph toolbar has **Import plan** (reads a `.json` file) and **Export plan** (downloads the current document), with the plan status beside them; root inputs, node parameters, and node policy bind to `state.plan` (What the HTTP API exposes) `INFO-037`. Imported plans apply then auto-plan when a flow file is present; otherwise the error says to select a `.py` flow file.
- `graph.js` renders the SVG DAG through pure `buildGraphView(plan, {label, inspection})`, imports `nodeKey`, reports selection by identity key (`selectedKey`, `data-node-key`) through `onSelect(key)`, and double-click resolves through `onResolve(key)`; `setGraphNodeStates` is keyed by node key. Provisional markers come from the `inspection` Map, never from plan node fields; provisional nodes carry the `provisional` class, a ` · provisional` meta suffix, and a title note.
- The node editor's **Resolve node** button (`#resolve-node`) enables for a selected non-root plan node with a complete plan; left-button double-click resolves a graph node directly. Both post `/api/resolve` with `flow_file`, `flow_name`, `plan`, and target `{name, path, instance}`, apply the returned plan, index provisional snapshots into `state.inspection`, preserve selection, and show a "Provisional resolved value" block when provisional. Parameter and policy edits clear stale inspection for that node.
- The node editor renders an `auto_resolve` checkbox for the selected occurrence; toggling it sets `state.plan.nodes[].auto_resolve` locally without replanning.
- Plan and resolve warnings appear in a separate left-panel list, not beside the affected value, so a dropped edit is missed until after planning.
- The graph keeps the last plan render's policy text until re-planning, so an edited policy can disagree with the graph.
- The verdict banner shows status, result, duration, node, attempt, error, failed nodes, log, and run id; values over 600 characters are abbreviated to 597 plus an ellipsis, with the full value in the tooltip.
- Parameters use type-driven widgets — checkbox, number, text, JSON textarea; `paramDisplay` derives editability and notes from `read_only`/`reason`, and read-only fields are disabled with that reason. A node list selects the root; the plan never stores it.
- Per-node policy fields come from the published `flow-plan/3` schema served by `/api/schema` and edit `state.plan.nodes[].policy`.
- An `EventSource` appends `log` records and shows `status` and `done`.
- Engine text reaches the DOM through `textContent`; the UI uses no `innerHTML` or CDN.
- `planDocument()` returns a deep copy; the plan carries no GUI annotation keys, so export and execution strip nothing.
