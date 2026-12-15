---
id: INFO-046
type: info
title: How findings are classified and closed
summary: Blocker routes to the owning layer; closed when checks pass
date: 2026-11-12
status: current
---

# How findings are classified and closed

## Purpose

The reviewer filing or closing a finding uses this node to see how findings are classified, routed, and closed; without it, a defect has no stated owner or closure condition.

---

A finding is one defect with evidence; it routes to the layer owning the defective fact and closes when that fact and the checks are green.

A blocker is contradictory state presented as current, a failing check or test, or a silent override; commit stops until it is fixed. A warning is a stale, duplicated, or misrouted fact, missing leaf sync, broken citation, or budget creep; fix it before commit, but it does not block other changes. A note is wording, summary drift, or a shape suggestion; fix it when the node is next touched.

The finding's home is the layer owning the defective fact; `07-review/` holds criteria, never an open finding or claim (How a change is reviewed before commit) `INFO-045`. Closure requires the owning leaf updated and `bdf check --strict` plus `bdf node-size --strict` green; a code change also passes `pytest` and `ruff` (How a change is reviewed before commit) `INFO-045`.
