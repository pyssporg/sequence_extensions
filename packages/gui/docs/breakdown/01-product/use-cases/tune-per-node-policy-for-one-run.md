---
id: CP-086
type: capability
title: Tune per-node policy for one plan occurrence
summary: Change policy fields for one occurrence in the current plan, not the code or its siblings; the edit stays in the plan until it is replaced
date: 2026-12-14
status: current
---

# Tune per-node policy for one plan occurrence

## Purpose

The operator facing a slow or unstable step uses this capability to change retry, backoff, timeout, and payload-saving policy for one occurrence in the current plan, so that step can be retried or audited without changing code; without it, policy is fixed by code.

---

The operator facing a slow or unstable step needs to retry it more, wait longer between attempts, or give it more time without editing the flow's code or changing the other occurrences. The change belongs to the current plan: it applies to each later run of that plan until the plan is replaced, and re-planning the flow re-applies the change to the same occurrence when that occurrence still exists.

**The request** is "let me retry this step harder, give it more time, or save its payloads without changing the code."

**The goal** is to change the policy of one occurrence in the current plan without changing the flow's code or its sibling occurrences.

**The observable outcome** is that the chosen occurrence accepts new retry, retry-delay, timeout, and save-payloads values; only that occurrence changes while its siblings keep their values; the flow code is unchanged; the changed policy travels with the plan into every later run of that plan; re-planning re-applies the change to the same occurrence and warns when that occurrence is gone; and an unchanged value is not treated as an edit.

1. Changing retry, retry delay, timeout, or save payloads for one occurrence changes only that occurrence; sibling occurrences keep their values.
2. The flow's code is unchanged, and the changed policy is carried in the plan into later runs of that plan.
3. Re-planning the flow re-applies the change to the same occurrence and warns when that occurrence no longer exists; a value equal to the fresh plan is not recorded as an edit.
4. Node parameters the flow binds in code cannot be changed in the same plan and show the reason.

**Where it fits.** It sits beside (Set a run's inputs in the browser) `CP-084` in the plan (See the plan as a graph) `CP-038` presents, and before (Start a run and read its verdict) `CP-085`. It tunes the same run that (Watch a run while it runs) `CP-062` shows, and that run can be stopped with (Cancel a running job) `CP-087`.

**Where it strains.** The protection for code-bound values covers node parameters, not policy: a policy the flow declares in code is not distinguished and stays editable. The edit lives in the current plan, never in the flow module; exporting and re-importing the plan carries it. It stays for later runs of that plan until the plan is replaced or the occurrence disappears, so it is not scoped to one execution. The graph keeps the policy text from the last plan until the plan is re-planned, so a just-edited policy can disagree with what the graph shows.
