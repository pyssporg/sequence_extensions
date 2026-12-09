---
id: CP-041
type: capability
title: Stop a run
summary: Cancel a running flow without restarting the server
date: 2026-11-12
status: current
---

# Stop a run

## Purpose

The operator ending a long or mistaken run uses this capability to cancel it
without restarting the server; without it, the only escape is a restart that
loses the session.

---

The operator cancels an active run; the run is marked cancelled and the server
keeps serving.

**The request** is "stop this run now."

**The goal** is to end a long or mistaken run without restarting the GUI.

**The observable outcome** is that a Cancel action is offered only during a
run; afterwards the run state reads cancelled and the log stays readable.

**Where it fits.** This applies during a run started from Execute
(Execute a flow and watch it run) `CP-040`; a cancelled run leaves the GUI
usable (Why every job runs in a subprocess) `INFO-030`.

**Where it strains.** Attempts already finished stay in the log; cancel is not
an undo.
