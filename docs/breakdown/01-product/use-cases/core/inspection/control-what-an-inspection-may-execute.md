---
id: CP-049
type: capability
title: Control what an inspection may execute
summary: Safe bodies may run during inspection; a chosen node expands on demand
date: 2026-12-09
status: current
---

# Control what an inspection may execute

## Purpose

The author or viewer deciding the cost and side effects of an inspection uses this capability to bound what may run; without it, inspection either stays shallow or runs expensive bodies.

---

The author marks bodies that are cheap and side-effect-free for inspection, and the viewer can expand a chosen node on demand; unmarked bodies stay unexecuted.

**The request** is "let the inspection open this cheap body, or this one node, without opening everything."

**The goal** is to expose nested nodes without running expensive or side-effecting bodies.

**The observable outcome** is that marked bodies run during inspection, a chosen node runs on demand with its prerequisites, and all other bodies stay unexecuted.

**Where it fits.** It applies to (Inspect a flow before a run) `CP-045`; the browser offers the same control in (Explore a deeper graph in the browser) `CP-053`.

**Where it strains.** The engine cannot verify the claim, so a mislabeled body runs its side effects; expanding an expensive node blocks the inspection for its duration.
