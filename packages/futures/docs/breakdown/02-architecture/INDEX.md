---
title: Architecture
summary: The graph substrate mechanics and its stable public surface
---

# Architecture

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **INFO-052** [Futures library mechanics](graph-substrate.md) — The dependency-graph facet — event-driven callback scheduling over a bounded thread pool, with lazy executor and atexit, pool-owned nodes, claim-only bind, scoped cancellation, chaining, and cycle detection — beside a bounded attempt in a child process
- **INFO-053** [Futures public interface](public-interface.md) — The stable futures surface is eleven names — GraphFuture, GraphPool, ProcessFuture, CycleError, AlreadyBoundError, UnboundNodeError, is_dependency, iter_postorder, dependency_graph, normalise_exception, settle_exception — plus the graph_future facade, the process_future module, and the mechanics module
- **INFO-054** [Futures attempt options and error contracts](futures-attempt-options-and-error-contracts.md) — Attempt options shared by GraphFuture and ProcessFuture, their validation and cancel behaviour, and the stable error contracts for the futures surface
- **INFO-055** [Futures module paths and extension seams](futures-module-paths-and-extension-seams.md) — The graph_future, process_future, and mechanics module paths, umbrella re-exports for the facade, and the supported five-hook subclass contract
<!-- pb:index:end -->
