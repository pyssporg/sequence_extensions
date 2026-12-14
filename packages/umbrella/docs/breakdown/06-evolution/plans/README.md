---
title: Plans
summary: The working plan for each selected IMP, written before its first code change and deleted when the IMP is implemented.
---

# Plans

One plan per selected IMP: the task contract that expands the IMP into ordered work with scope, acceptance, and verification. A plan is a working document, not a node — it carries no id, front matter, or layer, and its identity is the IMP it serves.

A plan is written when its IMP moves to selected and deleted when the IMP moves to implemented, after anything durable has moved to the owning leaves. The plan's shape is fixed by the change pipeline: intent, scope, steps with an owner, acceptance, verification, and the stop condition.

## Boundary

- Holds the plan for each selected IMP, named `<IMP-ID>-<slug>.md`.
- Holds no node and no stage of its own; the IMP is the tracker.
