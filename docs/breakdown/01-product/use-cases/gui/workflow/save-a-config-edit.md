---
id: CP-043
type: capability
title: Save a plan edit
summary: Export the edited plan as a plan.json download
date: 2026-11-12
status: current
---

# Save a plan edit

## Purpose

The operator keeping a plan change uses this capability to export the edited
document as a file; without it, the edit lives only in the browser session.

---

The operator edits the plan in the UI and exports it as a `plan.json` download
on an explicit action; the imported document is validated at Evaluate.

**The request** is "keep this plan change in a file I can commit or share."

**The goal** is that the downloaded document matches the plan the UI shows.

**The observable outcome** is that Export downloads the current `flow-plan/2`
document as `plan.json`; the GUI writes no project file and nothing is
downloaded until Export is pressed.

**Where it fits.** This follows a run or a plan edit
(Understand why a run failed) `CP-042`; the exported document can be
re-imported and feeds the next Evaluate
(See the graph before anything runs) `CP-038`.

**Where it strains.** Export strips the editability annotations; a hand-edited
JSON file is checked only when it is imported or evaluated.
