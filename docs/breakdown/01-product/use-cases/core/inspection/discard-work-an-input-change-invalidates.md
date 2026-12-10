---
id: CP-060
type: capability
title: Discard work an input change invalidates
summary: A changed input clears results computed from its old value
date: 2026-12-10
status: current
---

# Discard work an input change invalidates

## Purpose

The author changing an input uses this capability to clear results computed from the old value; without it, stale results survive the change and the inspection lies.

---

When an input changes, every result computed from its old value is no longer true. The caller makes the change, and the flow discards the old value and the work computed from it, then recomputes from the new value. Restoring a declared value clears the substituted value the same way.

**The request** is "throw away what the old value produced."

**The goal** is to keep the inspection honest after an input change, with no result from the old value left behind.

**The observable outcome** is that the changed step and the work computed from it lose their old results; later steps that depended on them wait again; recomputation starts from the new value.

1. Changing an input clears the result of the step it changed.
2. Work computed from the old value is cleared too.
3. Steps that depended on the cleared work wait again rather than reuse it.
4. Restoring the declared value clears the substituted value the same way.
5. A step whose result did not depend on the value keeps its result.

**The evidence** is that the public inspection path is not yet built, so no test yet proves that stale results are cleared.

**Where it fits.** It keeps (Re-inspect a flow with new parameters) `CP-051` honest, and (See what depends on a step) `CP-058` names the reach it clears.

**Where it strains.** Clearing cannot reach work that has already left the flow; a caller that copied a value elsewhere keeps the copy.
