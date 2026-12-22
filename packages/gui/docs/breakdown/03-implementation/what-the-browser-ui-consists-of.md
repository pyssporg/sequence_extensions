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
- Discovery imports the selected module. Selecting a card, including single-flow auto-selection, builds a local root draft with `buildRootPlan(card)` and makes no evaluate, resolve, or execute request. **Plan** calls `/api/evaluate` once, composes the root without executing child node bodies, and clears the draft only on current success.
- Root edits set `draft`, show `stale · Plan required`, preserve the old graph, and synchronize controls without a timer. Node edits stay local when idle; during Plan or Resolve they advance `planToken`, mark the draft stale, and discard the pending completion. State carries `planning`, `draft`, and monotonic `planToken`; Execute, Export, and Resolve refuse a stale draft.
- `state.plan` is a pure engine `flow-plan/3` document; `state.inspection` is a separate Map from `result.resolved`; `state.selectedKey` is an identity key or `ROOT_NODE_ID`.
- The project-root text field and **Open** button call `PUT /api/root`, clear the old selection, and reload the tree.
- The project files are a nested `role="tree"` list with lazy, cached directory expansion; **Open** also refreshes the root and expanded directories when the path is unchanged and keeps the selected `.py` highlighted.
- The toolbar has **Import plan**, **Plan**, **Export plan**, and plan status; inputs and policy bind to `state.plan` (What the HTTP API exposes) `INFO-037`. Import checks `schema === "flow-plan/3"`, follows the latest inventory generation, infers the root, and applies imported values as a local draft without evaluation. Single-node auto-selection never replaces an imported draft. Unsafe incomplete renders stay not planned; **Plan** reconciles a renderable draft.
- `graph.js` renders `buildGraphView(plan, {label, inspection})` and reports non-executing identity selection through `onSelect(key)`; only double-click resolves through `onResolve(key)`. Provisional class, meta, and title markers come only from the `inspection` Map. `setGraphNodeStates` uses the same node keys.
- The node editor's **Resolve node** button and graph double-click post `/api/resolve` with the plan and target `{name, path, instance}` for the current selection, apply the returned plan, preserve selection, and index provisional snapshots separately in `state.inspection`. Resolution can execute dependencies and write artifacts but writes no run log. Parameter and policy edits clear that node's inspection.
- The node editor renders an `auto_resolve` checkbox for the selected occurrence; toggling it sets `state.plan.nodes[].auto_resolve` locally without replanning.
- Plan and resolve warnings appear in a separate left-panel list, not beside the affected value, so a dropped edit is missed until after planning.
- The graph keeps the last plan render's policy text until re-planning, so an edited policy can disagree with the graph.
- The verdict banner shows status, result, duration, node, attempt, error, failed nodes, log, and run id; values over 600 characters are abbreviated to 597 plus an ellipsis, with the full value in the tooltip.
- Parameters use type-driven widgets — checkbox, number, text, JSON textarea; `paramDisplay` derives editability and notes from `read_only`/`reason`, and read-only fields are disabled with that reason. A node list selects the root; the plan never stores it.
- Per-node policy fields come from the published `flow-plan/3` schema served by `/api/schema` and edit `state.plan.nodes[].policy`.
- An `EventSource` appends `log` records and shows `status` and `done`.
- Engine text reaches the DOM through `textContent`; the UI uses no `innerHTML` or CDN.
- `planDocument()` returns a deep copy; the plan carries no GUI annotation keys, so export and execution strip nothing.
