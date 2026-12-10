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

The operator waiting on a long run uses this capability to watch attempts land
as they finish, so progress can be told from a stall; without it, the log stays
blank until the run ends.

---

An operator who has started a run and is waiting for it asks to watch it while
it runs. Each finished attempt should appear while the rest of the run
continues, and the run should keep reporting itself as under way until the last
attempt has been shown.

**The request** is "let me watch this run while it runs."

**The goal** is to see work land attempt by attempt, so a slow run looks like
movement and a stalled one does not.

**The observable outcome** is that each finished attempt becomes visible while
the run continues, not only at the end; a run still producing attempts reads
differently from one that has stopped producing them; what was shown during the
run matches the completed record afterwards; and the run stops reporting itself
as under way only after the last attempt appears.

1. Each finished attempt becomes visible while the run continues; attempts are
   not held back until the end.
2. A run that is still producing attempts is distinguishable from one that has
   stopped producing them.
3. The completed record matches what was shown while the run was going.
4. The run stops reporting itself as under way only after the last attempt
   appears.
5. Looking away and coming back does not lose attempts already shown.

**The evidence** is `tests/gui/test_jobs.py`: it drives a fake run to
completion and proves ordered log records and replay from a later index without
losing or duplicating records. `tests/gui/test_static.py::test_execute_payload_and_endpoints`
only checks that the page opens a live event stream and wires its status, log,
and done events. No test watches the page against a run that is still producing
attempts, so live arrival itself, and the difference between a slow run and a
stalled one, are not proven by a test; the ordered records and the page's
stream wiring are.

**Where it fits.** It sits after Execute starts a run from a previewed plan; the
attempts it shows are the same record the batch path produces, and holding
submitted work until Execute is (See a flow before it runs) `CP-031`.

**Where it strains.** A single long attempt shows nothing new until it finishes,
so a very long step looks like no progress at all. A hang appears only as the
absence of new attempts, not as a distinct condition; the view cannot tell a
hung step from one that is merely quiet.
