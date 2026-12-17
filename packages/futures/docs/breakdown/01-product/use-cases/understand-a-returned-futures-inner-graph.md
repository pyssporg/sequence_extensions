---
id: CP-092
type: capability
title: Understand a returned future's inner graph
summary: See inside the work a step hands back — the inner graph's shape before it runs, its value by driving it inline
date: 2026-12-17
status: current
---

# Understand a returned future's inner graph

## Purpose

The engineer whose step hands back another pending step uses this capability to see and understand the inner work instead of waiting blind; without it, the nested graph is a black box until the outer evaluation finishes.

---

When a step finishes by producing more work, the interesting part — what that work is — is hidden until it exists and is executed somewhere. The caller wants two things: to see the inner graph's shape the moment it is visible, and a way to drive it inline to see what it yields, without attaching it to an evaluation first.

**The request** is "show me what is inside the work my step hands to me."

**The goal** is a visible, inspectable inner graph, plus a inline drive that runs it now, yields its value, and reports its own returned work.

**The observable outcome** is that a returned pending graph is visible to the same inspection used for any built graph once the caller sees it; its own returned-work edges appear once it runs; driving it inline yields its value under the same standalone rules as any unbound node; and a cycle that forms through the returned work settles as an error instead of hanging.

1. A returned pending graph's shape is visible to the same inspection used for any built graph once it is visible to the caller — before it runs, with no returned-work edges.
2. Once the inner graph runs, its own returned-work edges appear alongside its declared wiring.
3. Driving a node inline yields its value under the same rules as any unbound node; a node already claimed by an evaluation refuses, and a node whose body hands back another graph future settles with an error rather than hanging.
4. A returned pending result produced outside the graph remains invisible as a step; the cycle formed through nested returned work is reported as an error, not a hang.

**The evidence** for the inner graph's visibility is `packages/futures/tests/test_shape.py:43` (`test_shape_records_returned_graph_futures_after_run`), `:56` (`test_shape_chain_visible_while_inner_future_is_still_pending`), and `:67` (`test_shape_of_unrun_graph_has_no_returned_edges`); for the inline drive, `packages/futures/tests/test_lifecycle.py:139` (`test_run_executes_standalone_without_binding`), `:145` (`test_run_twice_settles_once`), `:158` (`test_run_on_bound_node_raises`), `:166` (`test_run_respects_guard`), `:175` (`test_run_supports_process_mode`), and `:180` (`test_chained_run_raises_for_returned_graph_future`); the nested-work chain cases are `packages/futures/tests/test_graph_future.py:80`, `:89`, `:362`, and `:381`.

**Where it fits.** Inspecting any graph you hold directly, without running it, is (Inspect a graph's shape) `CP-088`; a step handing back a pending result is (Chain a returned future) `CP-067`; the inner graph's failure behaviour is (Decide what a failure does) `CP-076`; bounding each inner attempt is (Declare a step's attempt bound) `CP-090`.

**Where it strains.** The inner graph is invisible until the outer step actually returns it — inspection cannot show work that does not yet exist. The inline drive runs the body on the calling thread; it does not bind, schedule, or pool anything. A plain pending future returned (rather than a graph node) stays invisible to shape. If the inner work is already bound to an evaluation, it must be read through that evaluation, not driven inline.
