---
id: INFO-040
type: info
title: What the browser UI consists of
summary: Six static files, pure plan and run modules, plan import/export panel, SVG graph, no build step
date: 2026-12-22
status: current
---

# What the browser UI consists of

## Purpose

The reader modifying the front end uses this leaf to see which static assets own plan display and state; without it, the browser's structural and execution views can diverge.

---

The UI is six static files of vanilla JavaScript and CSS, loaded directly with no build or network step.

- `index.html` and `styles.css` provide the shell and presentation. `app.js` owns the controller and DOM and imports `plan.js`, `run.js`, and `graph.js`.
- `plan.js` holds pure helpers for real occurrence identity, parameters, downstream edits, deep-copy export, and display limits. `run.js` projects run state; `matchRunNode` uses only exact record `(node, path, instance)` identity, never argument scores, assignment heuristics, or arrival order.
- Discovery imports the selected module. Selecting a card uses transient discovery inputs and automatically calls `/api/evaluate`. An `auto_resolve=false` root starts root-only with zero child bodies; enabling it or targeted root Resolve expands exploration. Selection and editing never call `/api/resolve` or `/api/execute`.
- Root-input edits update `parameters`; non-root parameter, policy, and `auto_resolve` edits upsert exact-identity `overrides` entries and update cached display values only. Partial policies and dormant overrides survive. Status distinguishes `saved exploration · unvalidated`, `edited · unvalidated`, and synchronized results from the additive result flag. Monotonic `planToken` blocks stale overwrites.
- `state.plan` holds authoritative root inputs, explicit overrides, exploration, and cached view data. Cached `read_only`, `reason`, and effective values never decide execution authority. `state.rootInputs` exists only before the first valid plan. `state.planSynchronized` records saved versus synchronized display status. `state.inspection` is a separate root-inclusive Map, and `state.selectedKey` is full occurrence identity, including root id `0`.
- The toolbar imports and exports plans. V4 import selects `document.root.name` and evaluates preserved values after discovery; older versions are rejected as unsupported without changing active state. Export deep-copies the active structure without provisional values.
- `graph.js` renders real occurrences, argument edges, and returned relationships. Selection changes only active identity; double-click or Enter on a focused root or child resolves that identity. Resolve updates the same enlarged plan and inspection overlay. Edits mark the edited occurrence and transitive downstream inspection entries stale while preserving unrelated and upstream values.
- Execute completion applies post-execution `result.plan`, reveals actual recomposed children, preserves surviving selection and overrides, marks prior inspection stale, and replays records by exact identity. Failed completion prefers exception-carried partial structure and actual failure states over stale input. Completion status follows `plan_synchronized`: false before current-code synchronization stays saved or edited/unvalidated, while an actual Run remains synchronized. History replay does not replace the active plan.
- In structural form, every `$flow`-tagged value except `path` is read-only. Float tags display exact strings, including finite `1.0`, `-0.0`, `nan`, and infinities; unsafe integers retain exact decimal text. A path edit changes only the string inside its existing tag. Untagged primitives remain editable. Unsafe discovery defaults also stay exact read-only decimal strings until fresh construction decodes them.
- Engine `read_only` and `reason` metadata disables code-bound inputs with its reason. Policy fields come from the published v4 schema; root edits use `state.plan.root.policy`, and other occurrences use `plan.nodes[].policy`.
- The verdict banner shows run status, result, identity, timing, error, failures, and log. Values over 600 characters are abbreviated with the full value in the tooltip.
- Engine text reaches the DOM through `textContent`, never `innerHTML`; no CDN or project-file write path exists.
