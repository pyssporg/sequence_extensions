---
id: INFO-040
type: info
title: What the browser UI consists of
summary: Four static files, plan import/export panel, SVG graph, no build step
date: 2026-11-12
status: current
---

# What the browser UI consists of

## Purpose

The reader modifying the front end uses this leaf to see what the browser UI consists of and how it binds to the plan; without it, the static assets and their state model are unclear.

---

The UI is four static files of vanilla JavaScript and CSS, loaded directly with no build or network step.

- The files are `index.html`, `app.js`, `graph.js`, and `styles.css`; `app.js` imports `graph.js` as an ES module.
- A text field and **Open** button for the project root call `PUT /api/root`, clear the old selection, and reload the tree.
- The project files are a nested `role="tree"` list; directories expand in place, fetching one level lazily and caching children. The **Open** button doubles as **Refresh**: it re-fetches the root and every expanded directory when the typed path is unchanged, and the selected `.py` stays highlighted.
- The graph toolbar has **Import plan**, which reads a `.json` file, and **Export plan**, which downloads the current document, with the plan status beside them; root inputs, node parameters, and node policy are bound to `state.plan` (What the HTTP API exposes) `INFO-037`.
- `graph.js` renders the SVG DAG and reports selection through `data-node-id`; provisional nodes carry the `provisional` class, a ` · provisional` meta suffix, and a title note.
- The node editor's **Resolve node** button (`#resolve-node`) is enabled for a selected non-root plan node after Evaluate; it posts `/api/resolve` with `flow_file`, `flow_name`, `plan`, and target `{name, path, instance}`, merges provisional snapshots into plan nodes, preserves selection, and shows a "Provisional resolved value" block when the node is provisional.
- `styles.css` adds the provisional node and resolved-value styles.
- Parameters use type-driven widgets — checkbox, number, text, JSON textarea; read-only ones are disabled with the engine's reason. A node list selects the root; the plan never stores it.
- Per-node policy fields come from the published `flow-plan/3` schema served by `/api/schema` and edit `state.plan.nodes[].policy`.
- An `EventSource` appends `log` records and shows `status` and `done`.
- Engine text reaches the DOM through `textContent`; the UI uses no `innerHTML` and no CDN.
- Export and execution strip `editable`, `note`, `provisional`, and `resolved_value` in `planDocument()`.
