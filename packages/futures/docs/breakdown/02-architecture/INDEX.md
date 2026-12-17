---
title: Architecture
summary: The graph substrate mechanics and its stable public surface
---

# Architecture

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **INFO-052** [Futures library mechanics](graph-substrate.md) — The dependency-graph facet — event-driven bounded-pool scheduling, pool ownership, claim-only bind, scoped cancellation, chaining, cycle detection, named override invalidation with epoch guard, and shape snapshots — beside a bounded child-process attempt
- **INFO-053** [Futures public interface](public-interface.md) — The stable futures surface is nine names — GraphFuture, GraphPool, AttemptPolicy, CycleError, AlreadyBoundError, UnboundNodeError, Edge, GraphShape, snapshot — plus the node, policy, pool, mechanics, and shape module paths
- **INFO-054** [Futures attempt options and error contracts](futures-attempt-options-and-error-contracts.md) — Attempt options on GraphFuture, their validation and cancel behaviour, and the stable error contracts for the futures surface including named override
- **INFO-055** [Futures module paths and extension seams](futures-module-paths-and-extension-seams.md) — The node, policy, pool, mechanics, and shape module paths, promoted shape names, umbrella re-exports for the facade, and the supported five-hook subclass contract
<!-- pb:index:end -->
