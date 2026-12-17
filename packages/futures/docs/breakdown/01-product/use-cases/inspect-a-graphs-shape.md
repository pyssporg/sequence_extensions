---
id: CP-088
type: capability
title: Inspect a graph's shape and connections
summary: See a built graph's steps, order, edges, and roots as readable text and plain data before anything runs, and see resolved inner graphs and returned edges after a step returns one
date: 2026-12-17
status: current
---

# Inspect a graph's shape and connections

## Purpose

The engineer building tooling around a graph uses this capability to see its steps and connections before anything runs and again after returned work appears; without it, inspection means running the graph or re-deriving its wiring by hand.

---

A caller may hold a built graph and need to know what is in it — its steps, their order, its edges, and its roots — for a preview, a pre-flight check, or a layout. The view must come without starting work. When the caller explicitly resolves an outer step, without resolving unrelated downstream steps, and that step hands back an inner graph, a fresh view must show the resolved inner graph and its returned edge alongside declared edges. Both a readable text rendering and plain shape data are observable outcomes.

**The request** is "show me this graph's steps and connections without running it, and show me the resolved inner graph once I resolve an outer step that returns one."

**The goal** is a read-only view that names every reachable step, reports steps in evaluation order, lists each connection as an edge, reports roots, starts nothing, and reflects resolved inner work after the caller resolves its outer step.

**The observable outcome** is that a static view of a built graph reports its steps in order, its edges, and its roots as readable text and as plain data; rendering executes no step and starts no evaluation; pending results created outside the graph never appear as steps; resolving an outer step on its own runs that step and its prerequisites once while leaving unrelated downstream dependents unstarted, and once it returns an inner graph a fresh view includes the inner graph and returned edge `inner -> outer` alongside declared edges; steps with duplicate names stay distinguishable; and a cyclic graph fails visibly.

1. A built graph reports every reachable step, in evaluation order, its declared edges, and its roots, both as readable text and as plain data.
2. Rendering the view executes no step and starts no evaluation; a static view has no returned edges.
3. A pending result created outside the graph does not appear as a step.
4. The caller can explicitly resolve an outer step without resolving unrelated downstream steps; a fresh view then shows the inner graph and its returned edge `inner -> outer` alongside declared edges, and duplicate names remain distinguishable.
5. A cyclic graph fails visibly instead of rendering or looping forever.

**The evidence** is `packages/futures/tests/test_shape.py:10` (`test_shape_declared_graph_reports_postorder_nodes_and_edges`), `:24` (`test_shape_over_multiple_roots_preserves_argument_order`), `:33` (`test_shape_omits_plain_future_dependencies`), `:43` (`test_shape_records_returned_graph_futures_after_run`), `:56` (`test_shape_chain_visible_while_inner_future_is_still_pending`), `:67` (`test_shape_of_unrun_graph_has_no_returned_edges`), `:90` (`test_shape_of_self_returned_future_raises_cycle_error`), `:97` (`test_shape_names_are_promoted_on_the_facade`), `:109` (`test_graph_render_and_to_dict_before_run_show_declared_edges_and_execute_nothing`), `:154` (`test_graph_render_shows_returned_edge_in_dataflow_direction_after_run`), `:176` (`test_graph_render_duplicate_names_use_stable_indices_and_escape_names`), `:191` (`test_graph_render_callable_without_name_is_deterministic`), and `:208` (`test_explicit_outer_resolution_shows_inner_graph_without_running_dependents`, resolving an outer step without starting downstream dependents); a fresh view after a changed input is `packages/futures/tests/test_override.py:266` (`test_override_returned_inner_graph_survives_rerun_without_stale_edge`).

**Where it fits.** Building the graph being inspected is (Evaluate a dependency graph) `CP-066`; a step handing back a pending result is (Chain a returned future) `CP-067`; changing an input and refreshing the view is (Change one input and re-run only affected steps) `CP-091`.

**Where it strains.** The view is a read-only snapshot of what the graph has produced so far: it never resolves an outer step itself, and a returned edge is unknowable until the caller resolves that outer step and it returns the inner graph. Pending results created outside the graph stay invisible by design. The view is not a live watch; take another one to see more. A cyclic graph fails the view rather than rendering.
