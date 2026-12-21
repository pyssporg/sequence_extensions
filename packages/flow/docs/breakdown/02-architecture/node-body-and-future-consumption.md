---
id: INFO-015
type: info
title: Node body and future consumption
summary: A node body cannot consume a pending future in place — no mid-body await, no .result(), no iteration — so a fan-out list is concrete inside the body and the supported fan-out hands the producer's node to a fan-out node
date: 2026-12-21
status: current
---

# Node body and future consumption

## Purpose

The engineer writing a node body uses this node to know a pending future cannot be consumed inside that
body and which fan-out shape is supported; without it, a body deadlocks or breaks at run time.

---

A node call yields a fresh lazy `RecursiveFuture` handle, not its value; inside an active graph it registers an
occurrence, while outside a graph the handle is a detached root. A `.submit()` compatibility alias requires an active
graph and yields the same lazy handle without scheduling work. A body returns its raw result; argument handles resolve before
a dependent body runs, a returned handle or future becomes the node's returned work resolved recursively by futures, and
returned work must be direct or explicitly wrapped in `gather(...)` or futures `unpack(iterable)` (bare containers are
opaque and not followed); gathered work runs, and there is no mid-body await. An unreferenced handle is an unexecuted
occurrence: only work reachable through returned work, argument dependencies, or `gather` executes. A body receives resolved arguments, may call or submit nodes, and
cannot read a pending node's value in place, a deliberate contract, not a missing feature. `.result()` on an
incomplete future in a body raises guidance instead of deadlocking (the `RecursiveFuture` guard hook enforces this); it cannot
iterate a node handle either, so fan-out width is fixed when the body runs. `gather` creates a future-backed node
that resolves handles inside a value, preserving its shape, so fan-in stays future-first.

The supported fan-out shape produces the list in its own node and hands that node's handle to a separate
fan-out node as an argument; the list resolves before the fan-out body runs, and `gather` fans back in:

    @node
    def list_cases(cases_dir): return sorted(cases_dir.glob("*.csv"))
    @node
    def fan_out(cases, tolerance, out_dir):
        return gather([evaluate(simulate(c, out_dir), tolerance, out_dir) for c in cases])
    @node
    def campaign(cases_dir, tolerance, out_dir):
        return verdict(fan_out(list_cases(cases_dir), tolerance, out_dir), out_dir)

Locked by `packages/flow/tests/test_node.py:268` (`test_blocking_on_future_inside_body_raises_guard`,
`test_iterating_a_node_handle_inside_a_body_raises`), `packages/flow/tests/test_nested.py:18`
(`test_nesting_and_composite_fanout_on_one_worker`), and `packages/flow/tests/test_nested.py:72`
(`test_gather_preserves_container_shape`). The owning engine leaf is `INFO-011`.
