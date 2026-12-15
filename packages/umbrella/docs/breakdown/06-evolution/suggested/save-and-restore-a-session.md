---
id: IMP-032
type: imp
title: Save and restore a session
summary: Keep the flow, imported plan, and plan edits across reloads
date: 2026-11-12
status: suggested
---

# Save and restore a session

## Purpose

The GUI maintainer deciding whether reloads can keep working state uses this item to bound session persistence; without it, flow selection and plan edits disappear on every reload.

---

Can the GUI keep the selected flow, imported plan, and plan edits across a reload? A reload loses the flow selection and plan edits because no persistence exists today.

The change saves and restores one session, so the flow selection and edited plan document survive a reload. The risk is that stale state can outlive the plan it came from, so restoration must not present an old session as a current plan. Acceptance is that a reload restores the flow and the edited plan document.
