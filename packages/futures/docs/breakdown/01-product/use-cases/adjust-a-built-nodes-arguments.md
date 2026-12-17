---
id: CP-091
type: capability
title: Adjust a built node's arguments before it runs
summary: Replace a built step's inputs, or put them back to what it was built with, up until an evaluation claims it
date: 2026-12-17
status: current
---

# Adjust a built node's arguments before it runs

## Purpose

The engineer holding a built graph uses this capability to change a step's inputs after construction and to revert them again; without it, the graph must be rebuilt from scratch for every argument variation.

---

A graph may be built before all inputs are known — for a preview tool, a what-if pass, or a parameter sweep over the same structure. Changing one step's inputs must rewire its edges, and reverting must restore exactly the construction state, and both must stop to be safe once an evaluation has claimed the node.

**The request** is "change this step's inputs, and change them back, before it runs."

**The goal** is wholesale argument replacement with dependencies recomputed, and a wholesale restore of the construction-time arguments, both valid only before an evaluation claims the node.

**The observable outcome** is that replacing an argument rewires its edges — a new step dependency is honoured, a removed dependency is dropped — a reset restores the built arguments exactly, and after an evaluation claimed the node both operations refuse with an error naming the claim.

1. Overriding one argument rewires its edges: a new graph dependency is substituted, a removed dependency is dropped, and other arguments are unaffected in shape.
2. Replacement is wholesale: only the passed arguments remain.
3. Resetting restores the construction-time arguments, recomputing dependencies; an override followed by a reset returns the node to exactly its built state.
4. A reserved attempt-option name in an override is rejected with an error; once an evaluation claimed the node, both operations refuse.

**The evidence** is `packages/futures/tests/test_lifecycle.py:75` (`test_override_arguments_recomputes_dependencies`), `:87` (`test_override_arguments_wholesale_replacement`), `:95` (`test_override_arguments_rejects_reserved_names`), `:101` (`test_override_arguments_refuses_after_bind`), `:109` (`test_reset_arguments_restores_construction_arguments`), `:118` (`test_reset_arguments_recomputes_dependencies`), and `:131` (`test_reset_arguments_refuses_after_bind`).

**Where it fits.** The graph being adjusted is (Evaluate a dependency graph) `CP-066`; declaring how often a step may try is (Declare a step's attempt bound) `CP-090`; the plan-layer override and its reset in a running flow are the flow layer's own surface, not this one.

**Where it strains.** Both operations are valid only before an evaluation claims the node — after a claim, arguments are read-only to keep a claiming evaluation coherent. Replacement is wholesale, not a merge: pass the complete argument set. Arguments hold objects by reference; the caller owns what those objects contain. There is no per-argument query or merge API.
