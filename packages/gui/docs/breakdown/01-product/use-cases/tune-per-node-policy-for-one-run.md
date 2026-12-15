---
id: CP-086
type: capability
title: Tune per-node policy for one run
summary: Change retry and timeout for one occurrence of one run, not the code
date: 2026-12-14
status: current
---

# Tune per-node policy for one run

## Purpose

The operator rerunning a flaky step uses this capability to change retry and timeout policy for one occurrence of one run, so a slow or unstable step can be retried; without it, policy is fixed by code.

---

The operator selects one plan occurrence and edits its retry, retry-delay, or timeout fields. The edit sets that occurrence's `policy` in `state.plan.nodes[]` for the next Execute; the flow module and the other occurrences are left alone.

**The request** is "let me retry this step harder or give it more time, for this run only."

**The goal** is to change the policy of one occurrence without changing the flow module or its siblings.

**The observable outcome** is that the selected occurrence's policy fields accept new values; only that occurrence changes; the plan sent to the run carries the changed policy under the node's name, path, and instance; a re-Evaluate re-applies the difference to the freshly planned occurrence and warns when that identity is gone; and node parameters the flow binds in code are read-only in the same editor.

1. Selecting a node occurrence opens its retry, retry-delay, and timeout fields.
2. A policy edit changes that occurrence; sibling occurrences keep their values.
3. The changed policy is sent inside the plan's node entry, keyed by name, path, and instance.
4. A policy value equal to the fresh plan is not sent, and a stale identity is skipped with a warning.
5. Node parameters the flow binds in code are disabled and noted read-only in the same editor.

**The evidence** is `packages/gui/tests/test_static.py:419-425`, which checks the policy setter and the one-occurrence edit; `:427-465`, which runs both setters and proves a sibling's policy keeps its value; and `packages/gui/tests/test_engine.py:124-148`, which proves an override with a policy change targets one identity. `:75-122` proves that policy edit reaches the plan while its siblings keep their defaults; `:150-190` proves an unchanged value is not sent and a stale identity is skipped with a warning. The read-only node parameter is proven at `test_engine.py:57-73` and disabled in the editor at `app.js:855-861`, `:897-960`. No test clicks a policy input in a browser, no test asserts the browser payload carries `policy` (`app.js:659-671` is source only), and no test asserts a read-only policy field, because none exists: the policy fields at `app.js:1062-1112` are always editable.

**Where it fits.** It sits beside (Set a run's inputs in the browser) `CP-084` in the node editor for the plan (See the plan as a simple graph) `CP-038` draws, and before (Start a run and read its verdict) `CP-085`. It tunes the same run that (Watch a run while it runs) `CP-062` shows, and that run can be stopped with (Cancel a running job) `CP-087`.

**Where it strains.** The read-only rule covers node parameters the flow binds, not policy: the editor marks every policy field editable (`app.js:1062-1112`), and a value the flow sets in its decorator is not distinguished. The edit is per run only in the sense that it lives in the in-memory plan and never in the module (`app.js:648-682`); exporting the plan writes it to `plan.json`, and an import re-applies it (`app.js:731-750`; `engine.py:217-298`). The edit also stays for later Executes until the plan is replaced or re-Evaluated, so it is not scoped to one execution. The graph keeps the policy text from the last plan until re-Evaluate, so a just-edited policy can disagree with what the graph shows (`app.js:1048-1106`; `graph.js:257-263`).
