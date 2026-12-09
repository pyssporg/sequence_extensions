---
id: CP-044
type: capability
title: Switch the project root
summary: Open another project without restarting the server
date: 2026-11-12
status: current
---

# Switch the project root

## Purpose

The operator moving to another project uses this capability to switch the root
without restarting the server; without it, every project change costs a
restart.

---

The operator points the GUI at another directory and works there without
restarting the server.

**The request** is "open the other project directory here."

**The goal** is to move between projects in one session instead of restarting
the server.

**The observable outcome** is that the file tree, the health line, and new job
directories follow the chosen directory; the old flow and plan are cleared.

**Where it fits.** This comes before finding a flow
(Find and load a flow and its plan) `CP-036`, and only while no run is active.

**Where it strains.** A running job keeps the root it started with, so the
switch waits for it to finish.
