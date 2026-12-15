---
id: INFO-015
type: info
title: Node body and future consumption
summary: A node body cannot consume a pending future in place — no mid-body await, no .result(), no iteration — so a fan-out list is concrete inside the body and the supported fan-out hands the producer's node to a fan-out node
date: 2026-12-10
status: current
---

# Node body and future consumption

## Purpose

The engineer writing a node body uses this node to know a pending future cannot be consumed inside that body and which fan-out shape is supported; without it, a body deadlocks or breaks at run time.

---

A node body owns its work: it receives resolved arguments, may submit, and may
return a value, a node handle, or a container of handles. It cannot read a
pending node's value in place; that is a deliberate contract, not a missing
feature.

- `.submit(...)` yields a `FlowNode` handle, not its value. Resolution happens
  at the edges: argument handles are resolved before a dependent body runs; a
  returned handle or container settles the node by callback. There is no
  mid-body await.
- `.result()` on an incomplete node inside a body raises with guidance instead
  of deadlocking (the generic `GraphFuture` guard hook enforces this at the
  futures border), so a body cannot block on work it just submitted.
- A body cannot iterate a node handle either; fan-out width is fixed when the
  body runs, not discoverable before it.
- `gather` resolves the handles inside a value, preserving its shape, so
  fan-in stays future-first.

The supported fan-out shape produces the list in its own node and hands that
node's handle to a separate fan-out node as an argument — the list is resolved
before the fan-out body runs, and `gather` fans back in:

    @node
    def list_cases(cases_dir):            return sorted(cases_dir.glob("*.csv"))

    @node
    def fan_out(cases, tolerance, out_dir):
        sims = [simulate.submit(c, out_dir) for c in cases]
        return gather([evaluate.submit(s, tolerance, out_dir) for s in sims])

    @node
    def campaign(cases_dir, tolerance, out_dir):
        return verdict.submit(
            fan_out.submit(list_cases.submit(cases_dir), tolerance, out_dir),
            out_dir,
        )

Locked by `packages/flow/tests/test_node.py`:
`test_blocking_on_future_inside_body_raises_guard` and
`test_iterating_a_flow_node_inside_a_body_raises` (the rejected shapes), and
`packages/flow/tests/test_nested.py::test_nesting_and_composite_fanout_on_one_worker`
and `test_gather_preserves_container_shape` (the supported shape). The owning
engine leaf is `INFO-011`.
