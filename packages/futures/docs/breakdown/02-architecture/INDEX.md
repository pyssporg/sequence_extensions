---
title: Architecture
summary: The graph substrate mechanics and its stable public surface
---

# Architecture

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **INFO-052** [Futures library mechanics](graph-substrate.md) — The dependency-graph facet — event-driven bounded-pool scheduling, unowned nodes, exact node results with recursive pool-resolved returned work, submit/result and single-flight, lazy revision-driven re-evaluation, scoped cancellation, cycle detection, and shape snapshots — beside a bounded child-process attempt
- **INFO-053** [Futures public interface](public-interface.md) — The stable futures surface is seven names — AttemptPolicy, CycleError, Edge, RecursiveFuture, RecursivePool, GraphShape, snapshot — plus the node, policy, pool, mechanics, and shape module paths
- **INFO-054** [Futures attempt options and error contracts](futures-attempt-options-and-error-contracts.md) — Attempt options on RecursiveFuture, their validation and cancel behaviour, and the stable error contracts for the futures surface including named override and reset
- **INFO-055** [Futures module paths and extension seams](futures-module-paths-and-extension-seams.md) — The node, policy, pool, mechanics, and shape module paths, promoted shape names, umbrella re-exports for the facade, and the supported subclass and dispatch contract
<!-- pb:index:end -->
