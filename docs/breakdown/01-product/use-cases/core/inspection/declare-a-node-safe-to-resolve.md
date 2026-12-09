---
id: CP-049
type: capability
title: Declare a node safe to resolve
summary: The author marks which bodies an overview may execute to reveal children
date: 2026-12-09
status: current
---

# Declare a node safe to resolve

## Purpose

The flow author deciding which bodies an overview may execute uses this
capability to mark them; without it, expansion runs bodies that are expensive
or have side effects.

---

The author marks a node body as safe to resolve during an overview, so the
overview may execute it and reveal its children.

**The request** is "let the overview open this cheap body."

**The goal** is to expose nested nodes without running expensive or
side-effecting bodies.

**The observable outcome** is that marked bodies resolve during the overview
while unmarked bodies stay unexecuted.

**Where it fits.** It applies to
(Inspect a flow before a run) `CP-045` and
(See nodes created inside a node) `CP-046`.

**Where it strains.** The engine cannot verify the claim, so a mislabeled
body runs its side effects, and no engine capability exists yet.
