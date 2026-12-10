# 02-architecture — graph architecture

The substrate and its public surface: how callbacks schedule a bounded thread
pool, how a pool owns and cancels nodes, and which names a caller may rely on.

## Ask

"What does the graph substrate guarantee, and where does its interface end?" —
event-driven scheduling, lazy executor lifetime, bind versus result, pool-scoped
cancellation, chaining, cycle detection, and the stable surface.

## When to Read

- Before changing scheduling, lifetime, cancellation, or chaining behaviour.
- Before adding, removing, or re-exporting a public graph name.

## Boundary

- Holds architecture only.
- Per-method signatures, parameters, returns, and raises are the
  [graph reference](/packages/graph/docs/reference.md).
- Scheduling and lifetime semantics are [Graph substrate](graph-substrate.md);
  the public surface is [Graph public interface](public-interface.md).
- Capabilities are `01-product/`; implementation and verification facts are the
  package [breakdown](../README.md).
