# 02-architecture — futures architecture

The futures library and its public surface: how callbacks schedule a bounded
thread pool, how a pool owns and cancels nodes, how a child process is bounded,
and which names a caller may rely on.

## Ask

"What does the futures library guarantee, and where does its interface end?" —
event-driven scheduling, lazy executor lifetime, bind versus result, pool-scoped
cancellation, chaining, cycle detection, the bounded child-process attempt, and
the stable surface.

## When to Read

- Before changing scheduling, lifetime, cancellation, or chaining behaviour.
- Before adding, removing, or re-exporting a public futures name.

## Boundary

- Holds architecture only.
- Per-method signatures, parameters, returns, and raises are the
  [futures reference](/packages/futures/docs/reference.md).
- Scheduling and lifetime semantics are [Futures library mechanics](graph-substrate.md);
  the public surface is [Futures public interface](public-interface.md).
- Capabilities are `01-product/`; implementation and verification facts are the
  package [breakdown](../README.md).
