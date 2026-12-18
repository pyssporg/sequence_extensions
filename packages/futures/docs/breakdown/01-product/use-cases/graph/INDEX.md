---
title: Graph relationships
summary: The capabilities a program calls to compose a graph, inspect its shape and connections, validate it, map its relationships, and trace a cancellation's failure
---

# Graph relationships

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-088** [Inspect a graph's shape and connections](inspect-a-graphs-shape-and-connections.md) — Inspect a graph's reachable steps, order, roots, connections, and dependents without running it.
- **CP-094** [Compose steps whose inputs are other steps' results](compose-steps-whose-inputs-are-other-steps-results.md) — Declare steps whose inputs are other steps' results, including multi-input, shared, and outside pending inputs as value-only, without running anything.
- **CP-096** [See returned work and its connection after resolution](see-returned-work-and-its-connection-after-resolution.md) — Superseded by CP-088, which owns the graph shape view of declared and recorded returned connections.
- **CP-098** [Validate a graph and reject cycles](validate-a-graph-and-reject-cycles.md) — Check a graph or supplied relationships for cycles without executing or mutating anything, failing visibly on a cycle.
- **CP-099** [Traverse and map graph relationships](traverse-and-map-graph-relationships.md) — Walk a graph deterministically in dependency order and map each reachable step to its direct dependencies, failing visibly on a cycle.
- **CP-100** [Find the failed dependency behind a cancellation](find-the-failed-dependency-behind-a-cancellation.md) — From a cancelled step, find the nearest failed dependency behind it without changing anything, returning its error or none.
<!-- pb:index:end -->
