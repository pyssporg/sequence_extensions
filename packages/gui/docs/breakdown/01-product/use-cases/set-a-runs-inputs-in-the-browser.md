---
id: CP-084
type: capability
title: Set a run's inputs in the browser
summary: Edit root parameters and per-node values the plan exposes
date: 2026-12-14
status: current
---

# Set a run's inputs in the browser

## Purpose

The operator preparing a run uses this capability to set the root parameters and the per-node values the plan exposes, so the flow runs on their inputs; without it, only the defaults baked into code apply.

---

The operator selects the flow's input box or a plan step and edits the values shown there. Each edit lands in the plan document, not in a separate override list, and the next Evaluate or Execute uses the edited plan.

**The request** is "let me set the values this run should use."

**The goal** is to make the plan carry the operator's values for the root and for the step occurrences the plan exposes.

**The observable outcome** is that root parameters and node parameters show their types, defaults, and required marks; a changed value updates the plan; a value the flow code binds is shown read-only with a note; and a required input left empty stops Evaluate with its name.

1. Root parameters are editable with type-appropriate fields; a required parameter is marked, and an empty required value blocks Evaluate with its name.
2. A concrete plan step shows its parameter values, and an edit changes that occurrence only.
3. A parameter the flow code binds is disabled and carries a note, so the operator cannot change it in the editor.
4. An edited value is written into the plan document and reaches the executed run; an unchanged value is not pinned as an override.

**The evidence** is `packages/gui/tests/test_static.py:365-380`, which checks the preview and the required-input guard; `:409-417`, which checks that parameter edits write the plan rather than an override list; and `:427-465`, which runs the one-occurrence edit helper and proves a sibling keeps its value. `packages/gui/tests/test_engine.py:75-122` proves an edited node value is re-applied to one identity while its siblings keep the fresh defaults, and `:150-160` proves an unchanged value is not pinned; `:385-410` and `packages/gui/tests/test_api.py:293-327` prove an edited value reaches the run result. The editability heuristic is proven at `test_engine.py:57-73` and consumed by the editor at `app.js:855-861`; the editor itself, `app.js:996-1049`, has no DOM test.

**Where it fits.** It sits after (Pick a flow to run) `CP-083` has named the module and root, and before (Start a run and read its verdict) `CP-085`. It edits the plan (See the plan as a simple graph) `CP-038` draws, and the policy fields that share the editor are (Tune per-node policy for one run) `CP-086`; live progress after the start is (Watch a run while it runs) `CP-062`.

**Where it strains.** Only the values the plan exposes can be edited: a gather step carries no parameters (`engine.py:429-431`), an unsupported value becomes read-only with a note (`engine.py:476-505`), and an imported plan whose node identity no longer exists is skipped with a warning rather than applied (`engine.py:246-276`). The editor shows those warnings in its own list, not beside the field (`app.js:807`, `:1143-1156`), so an operator can miss that an edited value was dropped until after Evaluate.
