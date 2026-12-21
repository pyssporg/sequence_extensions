---
id: CP-062
type: capability
title: Watch a run while it runs
summary: Attempts appear while the run continues, not only at the end
date: 2026-12-10
status: current
---

# Watch a run while it runs

## Purpose

The operator waiting on a long run uses this capability to watch attempts land as they finish, so progress can be told from a stall; without it, the log stays blank until the run ends.

---

An operator who has started a run and is waiting for it asks to watch it while it runs. Each finished attempt appears while the rest of the run continues, and the run keeps reporting itself as under way until the last attempt has been shown.

**The request** is "let me watch this run while it runs."

**The goal** is to see work land attempt by attempt, so a slow run looks like movement and a stalled one does not.

**The observable outcome** is that each finished attempt becomes visible while the run continues, not only at the end; a run still producing attempts reads differently from one that has stopped producing them; what was shown during the run matches the completed record afterwards; and the run stops reporting itself as under way only after the last attempt appears.

1. Each finished attempt becomes visible while the run continues; attempts are not held back until the end.
2. A run that is still producing attempts is distinguishable from one that has stopped producing them.
3. The completed record matches what was shown while the run was going.
4. The run stops reporting itself as under way only after the last attempt appears.
5. Looking away and coming back does not lose attempts already shown.

**Where it fits.** It sits after a run starts from the plan (Prepare a run in the browser) `CP-038` prepares and after (Start a run and read its verdict) `CP-085` begins it; the attempts it shows come from the same run record the other surfaces show, and stopping that run early belongs to (Cancel a running job) `CP-087`. Holding a previewed plan from running belongs to flow preview.

**Where it strains.** A single long attempt shows nothing new until it finishes, so a very long step looks like no progress at all. A hang appears only as the absence of new attempts, not as a distinct condition; the view cannot tell a hung step from one that is merely quiet.
