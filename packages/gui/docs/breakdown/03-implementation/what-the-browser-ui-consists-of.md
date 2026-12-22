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
- Discovery imports the selected module. Selecting a card, including single-flow auto-selection, builds a root draft and automatically calls `/api/evaluate` to compose the root without executing child node bodies. Selection and editing never call `/api/resolve` or `/api/execute`. The plan stays visible with building or synchronizing status.
- Root edits debounce for 300 ms into one latest-value evaluation while preserving the current graph. Node edits stay current when idle; during planning they advance `planToken` and schedule reconciliation, while during Resolve they invalidate only the outdated completion and mark inspection stale. Monotonic `planToken` blocks stale overwrites; Execute, Export, and Resolve wait for current synchronization.
- `state.plan` is a pure engine `flow-plan/3` document; `state.inspection` is a separate Map from `result.resolved`; `state.selectedKey` is an identity key or `ROOT_NODE_ID`.
- The project-root text field and **Open** button call `PUT /api/root`, clear the old selection, and reload the tree.
- The project files are a nested `role="tree"` list with lazy, cached directory expansion; **Open** also refreshes the root and expanded directories when the path is unchanged and keeps the selected `.py` highlighted.
- The toolbar has **Import plan**, **Export plan**, and plan status; inputs and policy bind to `state.plan` (What the HTTP API exposes) `INFO-037`. Import checks `schema === "flow-plan/3"`, follows the latest inventory generation, infers the root, applies imported values, and automatically evaluates them. Import before file selection retains one draft through discovery and evaluates after root inference. Single-node auto-selection never replaces an imported draft.
- `graph.js` renders `buildGraphView(plan, {label, inspection})` and reports non-executing identity selection through `onSelect(key)`; only double-click resolves through `onResolve(key)`. `inspectionStatus` derives provisional resolved, unresolved, resolving, and stale classes and labels solely from the `inspection` Map. `setGraphNodeStates` uses the same node keys.
- The node editor's **Resolve node** button and graph double-click post `/api/resolve` with the plan and target `{name, path, instance}` for the current selection, update the same plan, preserve active occurrence identity when it still exists, and replace `state.inspection`. Resolution can execute dependencies and write artifacts but writes no run log. Parameter, policy, and `auto_resolve` edits mark the edited occurrence and every transitive downstream inspection entry stale through current plan edges. Unrelated and upstream resolved values stay current; active stale displays are replaced and graph classes rerender immediately.
- The node editor renders an `auto_resolve` checkbox for the selected occurrence; toggling it edits `state.plan.nodes[].auto_resolve` locally.
- Plan and resolve warnings appear in a separate left-panel list, not beside the affected value, so a dropped edit is missed until after planning.
- The graph keeps the last plan render's policy text until re-planning, so an edited policy can disagree with the graph.
- The verdict banner shows status, result, duration, node, attempt, error, failed nodes, log, and run id; values over 600 characters are abbreviated to 597 plus an ellipsis, with the full value in the tooltip.
- Parameters use type-driven widgets — checkbox, number, text, JSON textarea; `paramDisplay` derives editability and notes from `read_only`/`reason`, and read-only fields are disabled with that reason. A node list selects the root; the plan never stores it.
- Per-node policy fields come from the published `flow-plan/3` schema served by `/api/schema` and edit `state.plan.nodes[].policy`.
- An `EventSource` appends `log` records and shows `status` and `done`.
- Engine text reaches the DOM through `textContent`; the UI uses no `innerHTML` or CDN.
- `planDocument()` returns a deep copy; the plan carries no GUI annotation keys, so export and execution strip nothing.
