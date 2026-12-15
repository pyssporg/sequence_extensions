---
title: Architecture
summary: The graph substrate mechanics and its stable public surface
---

# Architecture

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **INFO-052** [Graph substrate](graph-substrate.md) — Event-driven callback scheduling over a bounded thread pool, with lazy executor and atexit, pool-owned nodes, pure bind, scoped cancellation, chaining, and cycle detection
- **INFO-053** [Graph public interface](public-interface.md) — The stable graph surface is GraphFuture, GraphPool, CycleError, AlreadyBoundError, UnboundNodeError, is_dependency, iter_postorder, dependency_graph, normalise_exception, settle_exception, and the graph_future module; the umbrella re-exports three names and the extension seams stay internal
<!-- pb:index:end -->
