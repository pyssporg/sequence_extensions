---
id: INFO-045
type: info
title: How a change is reviewed before commit
summary: Leaf first, then checks, tests, and a browser pass
date: 2026-11-12
status: current
---

# How a change is reviewed before commit

## Purpose

The contributor committing a change uses this node to see the pre-commit review pass and its definition and code gates; without it, changes skip the owning leaf or the checks.

---

A change is reviewed before commit by reading its owning leaf, syncing state, then passing the definition and code gates.

The review reads the owning leaf before code and keeps it current in the same change; the breakdown wins on disagreement until a decision changes it. The definition gates are `bdf check --strict` and `bdf node-size --strict` run from the breakdown root. The code gates are `pytest` and `ruff check packages tests`; the workspace setup and test procedure owns the commands. For a UI change, start the GUI on `packages/gui/examples/imaginary_flow`, evaluate the `pipeline` flow, then execute it and read the run log; the GUI package owns the walkthrough. Never hand-edit `## Contents` rows or registers; release builds rebuild them with `bdf registers`.
