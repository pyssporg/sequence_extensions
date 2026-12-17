---
id: CP-088
type: capability
title: Inspect a graph's shape
summary: See a built graph's steps and their connections, in evaluation order, without executing anything
date: 2026-12-17
status: current
---

# Inspect a graph's shape

## Purpose

The engineer building tooling around a built graph uses this capability to see its steps and edges before anything runs; without it, inspecting a graph means running it or re-deriving its wiring by hand.

---

A caller may hold a built graph and need to know what is in it — its steps, their order, and which step produces which input — for a preview, a pre-flight check, or a layout. The answer must come without starting work, and once work starts it must be possible to see edges the running steps create.

**The request** is "show me this graph's steps and connections without running it."

**The goal** is an inspection that names every reachable step, reports them in the order they would be evaluated, lists each wiring as an edge, and starts nothing.

**The observable outcome** is that a snapshot of a built graph reports its steps in evaluation order and each argument dependency as an edge; plain pending results created outside the graph never appear as steps; a snapshot of a graph whose steps have not run reports no returned-work edges.

1. A built graph reports every reachable step, in the order they would be evaluated, and each argument dependency as an edge.
2. Steps outside the requested subgraph are absent.
3. A pending result produced outside the graph does not appear as a step.
4. Snapshotting an unrun graph reports no returned-work edges; the snapshot binds nothing and runs nothing.

**The evidence** is `packages/futures/tests/test_shape.py:10` (`test_shape_declared_graph_reports_postorder_nodes_and_edges`), `:24` (`test_shape_over_multiple_roots_preserves_argument_order`), `:33` (`test_shape_omits_plain_future_dependencies`), `:67` (`test_shape_of_unrun_graph_has_no_returned_edges`), `:76` (`test_shape_omits_plain_returned_futures`), and `:97` (`test_shape_keeps_facade_surface_unchanged`).

**Where it fits.** Building the graph being inspected is (Evaluate a dependency graph) `CP-066`; edges created by returned work are described by (Chain a returned future) `CP-067`; seeing inside the graph hidden by returned work is (Understand a returned future's inner graph) `CP-092`.

**Where it strains.** The snapshot is read-only and reports only what the graph has already produced: an edge from a step that has not yet handed back its pending result is unknowable until it happens; plain futures stay invisible by design; the inspection is a snapshot, not a watch — take another one to see more.
