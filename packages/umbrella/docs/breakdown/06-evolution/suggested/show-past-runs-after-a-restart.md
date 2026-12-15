---
id: IMP-035
type: imp
title: Show past runs after a restart
summary: List earlier jobs from their on-disk directories
date: 2026-11-12
status: suggested
---

# Show past runs after a restart

## Purpose

The GUI maintainer deciding whether the UI should list earlier jobs after a restart uses this item to bound loading on-disk job summaries; without it, completed runs stay unreachable from the browser.

---

Should the UI list completed jobs created before the current server process? Job records live in memory only, so a restart leaves their directories on disk but unreachable from the UI; the GUI breakdown records this gap.

The change loads job summaries from `.seq_ext_gui/jobs/*` at startup and lists them with status and log links. The risk is stale or half-written results, and job ids must come from the directory name, never from client input. Acceptance is that after a restart, a completed run from before the restart is listed with its status and its log.
