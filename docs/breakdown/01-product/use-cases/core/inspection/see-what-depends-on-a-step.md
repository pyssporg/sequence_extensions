---
id: CP-058
type: capability
title: See what depends on a step
summary: Which later steps wait on a value, before a change
date: 2026-12-10
status: current
---

# See what depends on a step

## Purpose

The author judging the blast radius of a change uses this capability to see which later steps consume a step's value; without it, a change is made blind to what it invalidates.

---

Before changing a value or opening a step, the author asks which later steps receive it. The answer lists, for one step, the direct steps whose inputs hold its value; the author follows those onward to judge the full reach. The answer is structural: it names consumers without running them and without inventing values.

**The request** is "what uses this value if I change it?"

**The goal** is to judge the blast radius of a change before making it.

**The observable outcome** is that the caller sees the steps that consume one step's value, can follow them onward, and nothing has run to produce the answer.

1. For one step, the direct consumers are listed.
2. Each listed consumer can be followed to its own consumers.
3. The answer is structural; no step runs to produce it.
4. A step with no consumers reports none rather than an empty value.
5. The answer names direct consumers only; the caller assembles the full reach.

**The evidence** is that the public inspection path is not yet built, so no test yet proves the consumer list.

**Where it fits.** It complements (Inspect a flow before a run) `CP-045` by naming forward consumers, and (Discard work an input change invalidates) `CP-060` uses this reach to clear stale work.

**Where it strains.** A deep chain still requires following each step, and a step that has not run yet may gain consumers only when its inner work is opened.
